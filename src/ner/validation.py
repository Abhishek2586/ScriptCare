"""
Drug Validation and Spelling Correction System
Validates extracted drug names against authoritative databases and provides corrections
"""

import sqlite3
import json
try:
    import pandas as pd
    HAS_PANDAS = True
except ImportError:
    HAS_PANDAS = False

from typing import List, Dict, Tuple, Optional, Any
from pathlib import Path
import re
from difflib import get_close_matches
from difflib import SequenceMatcher
try:
    from rapidfuzz import process, fuzz  # type: ignore
except Exception:  # pragma: no cover
    process = None  # type: ignore
import pickle

class DrugValidator:
    """Validates drug names against authoritative databases"""
    
    def __init__(self, drug_db_path: str = "data/ner/drug_database.db"):
        # Resolve paths relative to the ScriptCare package folder so the
        # validator works regardless of current working directory.
        # validation.py: .../ScriptCare/src/ner/validation.py
        # parents[2] == .../ScriptCare
        self.project_root = Path(__file__).resolve().parents[2]
        self.data_root = self.project_root / "data"

        if Path(drug_db_path).is_absolute():
            self.drug_db_path = str(Path(drug_db_path))
        else:
            self.drug_db_path = str(self.project_root / drug_db_path)

        self.conn = None
        self.drug_names = set()
        self.drug_info = {}
        self.init_database()
        self.load_drug_data()
    
    def init_database(self):
        """Initialize SQLite database for drug information"""
        Path(self.drug_db_path).parent.mkdir(parents=True, exist_ok=True)
        
        self.conn = sqlite3.connect(self.drug_db_path)
        cursor = self.conn.cursor()
        
        # Create tables
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS drugs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                generic_name TEXT,
                brand_name TEXT,
                drug_class TEXT,
                atc_code TEXT,
                rxnorm_cui TEXT,
                source TEXT,
                confidence REAL DEFAULT 1.0
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS drug_synonyms (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                drug_id INTEGER,
                synonym TEXT,
                FOREIGN KEY (drug_id) REFERENCES drugs (id)
            )
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_drug_name ON drugs(name)
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_synonym ON drug_synonyms(synonym)
        ''')
        
        self.conn.commit()
    
    def load_drug_data(self):
        """Load drug data from various sources"""
        # Check if database is already populated
        cursor = self.conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM drugs")
        count = cursor.fetchone()[0]
        if count > 0:
            print(f"Database already populated with {count} drugs. Skipping CSV loading.")
            self.build_lookup_tables()
            return

        # Load from existing CSV files (Only keep all_india_drug_bank which has real commercial names)
        csv_files = [
            str(self.data_root / "raw" / "all_india_drug_bank.csv"),
        ]
        
        for csv_file in csv_files:
            if Path(csv_file).exists():
                self.load_from_csv(csv_file)
        
        # Build in-memory lookup
        self.build_lookup_tables()
        
        print(f"Loaded {len(self.drug_names)} drug names")
    
    def load_from_csv(self, csv_file: str):
        """Load drug data from CSV file"""
        try:
            if not HAS_PANDAS:
                import csv
                with open(csv_file, 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    for row_dict in reader:
                        try:
                            # 1. Active Ingredient(s)
                            if 'ActiveIngredient' in row_dict and row_dict['ActiveIngredient']:
                                ingredients = [i.strip() for i in row_dict['ActiveIngredient'].split(';')]
                                for ingredient in ingredients:
                                    if ingredient and len(ingredient) > 2:
                                        self.drug_names.add(ingredient)
                                        # Basic info
                                        if ingredient not in self.drug_info:
                                            self.drug_info[ingredient] = {
                                                'type': 'ingredient',
                                                'class': row_dict.get('EPC', ''),
                                                'routes': row_dict.get('Route', ''),
                                            }
                            
                            # 2. Brand Name
                            if 'ProprietaryName' in row_dict and row_dict['ProprietaryName']:
                                brand_name = str(row_dict['ProprietaryName']).strip().upper()
                                if brand_name and len(brand_name) > 2:
                                    self.drug_names.add(brand_name)
                                    if brand_name not in self.drug_info:
                                        self.drug_info[brand_name] = {
                                            'type': 'brand',
                                            'ingredient': row_dict.get('ActiveIngredient', ''),
                                            'class': row_dict.get('EPC', '')
                                        }
                        except Exception:
                            continue
                
                self.drug_names = {d for d in self.drug_names if isinstance(d, str)}
                return True

            df = pd.read_csv(csv_file, low_memory=False)
            
            for row in df.itertuples(index=False):
                row_dict = row._asdict()
                
                # Try different column names
                name = None
                for col in ['drug_name', 'name', 'generic_name', 'Drug Name']:
                    if col in row_dict and pd.notna(row_dict[col]):
                        name = str(row_dict[col]).strip()
                        break
                
                if name:
                    self.insert_drug(name, row_dict, csv_file)
            
            self.conn.commit()
            print(f"Loaded drugs from {csv_file}")
            
        except Exception as e:
            print(f"Error loading {csv_file}: {e}")
    
    def load_from_json(self, json_file: str):
        """Load drug data from JSON file"""
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            cursor = self.conn.cursor()
            
            if isinstance(data, list):
                for item in data:
                    if isinstance(item, str):
                        self.insert_drug(item, {}, json_file)
                    elif isinstance(item, dict):
                        name = item.get('name') or item.get('drug_name')
                        if name:
                            self.insert_drug(name, item, json_file)
            
            self.conn.commit()
            print(f"Loaded drugs from {json_file}")
            
        except Exception as e:
            print(f"Error loading {json_file}: {e}")
    
    def insert_drug(self, name: str, metadata: Dict, source: str):
        """Insert drug into database"""
        cursor = self.conn.cursor()
        
        try:
            cursor.execute('''
                INSERT OR REPLACE INTO drugs 
                (name, generic_name, brand_name, drug_class, atc_code, rxnorm_cui, source)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                name.lower(),
                metadata.get('generic_name', ''),
                metadata.get('brand_name', ''),
                metadata.get('drug_class', metadata.get('Therapeutic Class', '')),
                metadata.get('atc_code', ''),
                metadata.get('rxnorm_cui', ''),
                source
            ))
            
            # Add synonyms if available
            synonyms = metadata.get('synonyms', [])
            if isinstance(synonyms, list):
                drug_id = cursor.lastrowid
                for synonym in synonyms:
                    cursor.execute('''
                        INSERT INTO drug_synonyms (drug_id, synonym)
                        VALUES (?, ?)
                    ''', (drug_id, synonym.lower()))
        
        except sqlite3.IntegrityError:
            # Drug already exists, update if needed
            pass
    
    def build_lookup_tables(self):
        """Build in-memory lookup tables for fast access"""
        cursor = self.conn.cursor()
        
        # Load all drug names
        cursor.execute('SELECT name, id FROM drugs')
        for name, drug_id in cursor.fetchall():
            self.drug_names.add(name)
            self.drug_info[name] = {'id': drug_id, 'type': 'primary'}
        
        # Load synonyms
        cursor.execute('''
            SELECT d.name, ds.synonym, d.id 
            FROM drugs d 
            JOIN drug_synonyms ds ON d.id = ds.drug_id
        ''')
        for name, synonym, drug_id in cursor.fetchall():
            self.drug_names.add(synonym)
            self.drug_info[synonym] = {'id': drug_id, 'type': 'synonym', 'primary_name': name}
    
    # Regex pattern for text that looks like chemical notation / gibberish
    _GIBBERISH_RE = re.compile(
        r'[()\[\]{}]'            # brackets typical of chemical notation
        r'|\d+-\d+'              # number-hyphen-number  e.g. "2-5"
        r'|^[A-Z]-'              # starts with single capital + hyphen e.g. "S)-"
        r'|-$'                   # ends with hyphen
        r'|^\W'                  # starts with non-word character
    )

    @staticmethod
    def _looks_like_gibberish(text: str) -> bool:
        """Return True if text is likely OCR gibberish rather than a real drug name."""
        if not text or len(text.strip()) < 4:
            return True
        t = text.strip()
        # Reject if >40% non-alpha characters
        alpha_count = sum(1 for c in t if c.isalpha())
        if alpha_count / max(len(t), 1) < 0.60:
            return True
        # Reject chemical notation patterns
        if DrugValidator._GIBBERISH_RE.search(t):
            return True
        return False

    def validate_drug(self, drug_name: str) -> Dict:
        """Validate a drug name against the database"""
        drug_name_lower = drug_name.lower().strip()

        # Reject obviously invalid names early
        if self._looks_like_gibberish(drug_name_lower):
            return {
                'valid': False,
                'match_type': 'rejected_gibberish',
                'similarity': 0.0,
                'original_input': drug_name
            }
        
        # Exact match
        if drug_name_lower in self.drug_names:
            info = self.drug_info[drug_name_lower].copy()
            info['valid'] = True
            info['match_type'] = 'exact'
            info['similarity'] = 1.0
            return info
        
        # Fuzzy matching (stricter: 85% threshold + length ratio check)
        matches = self.find_similar_drugs(drug_name_lower, limit=5)

        # Filter matches: reject if candidate length differs by >50% from query
        query_len = len(drug_name_lower)
        filtered_matches = [
            (name, score) for name, score in matches
            if score >= 0.85 and (
                0.5 <= len(name) / max(query_len, 1) <= 2.0
            )
        ]
        
        if filtered_matches:
            best_match = filtered_matches[0]
            info = self.drug_info.get(best_match[0], {}).copy()
            info.update({
                'valid': True,
                'match_type': 'fuzzy',
                'similarity': best_match[1],
                'suggested_correction': best_match[0],
                'original_input': drug_name
            })
            return info
        
        # No good match found
        return {
            'valid': False,
            'match_type': 'none',
            'similarity': 0.0,
            'suggested_corrections': matches[:3] if matches else [],
            'original_input': drug_name
        }
    
    def find_similar_drugs(self, drug_name: str, limit: int = 5) -> List[Tuple[str, float]]:
        """Find similar drug names using fuzzy matching"""
        if not self.drug_names:
            return []

        candidates = list(self.drug_names)
        if process is not None:
            # rapidfuzz returns a list of tuples: (match, score, index)
            matches = process.extract(drug_name, candidates, limit=limit, scorer=fuzz.QRatio)
            return [(match[0], match[1] / 100.0) for match in matches if match[1] >= 60]

        # Fallback: difflib similarity in [0,1], heavily filtered to prevent freezes
        query_len = len(drug_name)
        filtered = [c for c in candidates if abs(len(c) - query_len) <= 3 and c and drug_name and c[0] == drug_name[0]]
        scored = [(cand, SequenceMatcher(None, drug_name, cand).ratio()) for cand in filtered]
        scored.sort(key=lambda x: x[1], reverse=True)
        return [(match, score) for match, score in scored[:limit] if score >= 0.6]
    
    def batch_validate(self, drug_names: List[str]) -> List[Dict]:
        """Validate multiple drug names"""
        results = []
        for drug_name in drug_names:
            result = self.validate_drug(drug_name)
            results.append(result)
        return results
    
    def get_drug_details(self, drug_name: str) -> Dict:
        """Get detailed information about a drug"""
        drug_name_lower = drug_name.lower().strip()
        
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT * FROM drugs WHERE name = ? OR id = ?
        ''', (drug_name_lower, self.drug_info.get(drug_name_lower, {}).get('id')))
        
        row = cursor.fetchone()
        if row:
            columns = [desc[0] for desc in cursor.description]
            return dict(zip(columns, row))
        
        return {}
    
    def close(self):
        """Close database connection"""
        if getattr(self, 'conn', None) is not None:
            try:
                self.conn.close()
            except Exception:
                pass

    def __del__(self):
        """Ensure connection is closed on deletion"""
        self.close()

class SpellingCorrector:
    """Spelling correction for medical terms"""
    
    def __init__(self, drug_validator: DrugValidator):
        self.drug_validator = drug_validator
        self.medical_terms = self.load_medical_terms()
        self.common_misspellings = self.load_common_misspellings()
    
    def load_medical_terms(self) -> set:
        """Load medical terms dictionary"""
        terms = set()
        
        # Add drug names
        terms.update(self.drug_validator.drug_names)
        
        # Add medical abbreviations and terms
        medical_terms = [
            'tablet', 'capsule', 'syrup', 'injection', 'ointment', 'cream', 'gel',
            'drop', 'drops', 'spray', 'inhaler', 'patch', 'suppository',
            'milligram', 'gram', 'microgram', 'international unit', 'milliliter', 'liter',
            'oral', 'intravenous', 'intramuscular', 'subcutaneous', 'topical', 'inhaled',
            'once', 'twice', 'three', 'four', 'daily', 'day', 'hour', 'week', 'month'
        ]
        
        terms.update(medical_terms)
        return terms
    
    def load_common_misspellings(self) -> Dict[str, str]:
        """Load common medical misspellings"""
        return {
            'amoxycillin': 'amoxicillin',
            'paracetamol': 'paracetamol',  # Keep both as they're both valid
            'ibuprofen': 'ibuprofen',
            'aspirin': 'aspirin',
            'metformin': 'metformin',
            'insulin': 'insulin',
            'atorvastatin': 'atorvastatin',
            'lisinopril': 'lisinopril',
            'omeprazole': 'omeprazole',
            'simvastatin': 'simvastatin',
            'losartan': 'losartan',
            'gabapentin': 'gabapentin',
            'sertraline': 'sertraline',
            'fluoxetine': 'fluoxetine',
            'albuterol': 'albuterol',
            'levothyroxine': 'levothyroxine',
            'azithromycin': 'azithromycin',
            'metoprolol': 'metoprolol',
            'hydrochlorothiazide': 'hydrochlorothiazide',
            'furosemide': 'furosemide',
            'prednisone': 'prednisone',
            'warfarin': 'warfarin',
            'digoxin': 'digoxin',
            'amoxicilin': 'amoxicillin',
            'amoxil': 'amoxicillin',
            'panadol': 'paracetamol',
            'tylenol': 'paracetamol',
            'advil': 'ibuprofen',
            'motrin': 'ibuprofen',
            'glucophage': 'metformin',
            'lipitor': 'atorvastatin',
            'zestril': 'lisinopril',
            'prinivil': 'lisinopril',
            'prilosec': 'omeprazole',
            'zocor': 'simvastatin',
            'cozaar': 'losartan',
            'neurontin': 'gabapentin',
            'zoloft': 'sertraline',
            'prozac': 'fluoxetine',
            'ventolin': 'albuterol',
            'synthroid': 'levothyroxine',
            'zithromax': 'azithromycin',
            'lopressor': 'metoprolol',
            'hydrodiuril': 'hydrochlorothiazide',
            'lasix': 'furosemide',
            'coumadin': 'warfarin',
            'lanoxin': 'digoxin'
        }
    
    def correct_spelling(self, word: str) -> Dict:
        """Correct spelling of a medical term"""
        word_lower = word.lower().strip()
        
        # Check if it's already correct
        if word_lower in self.medical_terms:
            return {
                'original': word,
                'corrected': word,
                'correction_needed': False,
                'confidence': 1.0,
                'method': 'exact'
            }
        
        # Check common misspellings
        if word_lower in self.common_misspellings:
            corrected = self.common_misspellings[word_lower]
            return {
                'original': word,
                'corrected': corrected,
                'correction_needed': True,
                'confidence': 0.95,
                'method': 'dictionary'
            }
        
        # Use fuzzy matching for drug names
        if self.drug_validator:
            validation = self.drug_validator.validate_drug(word)
            if validation['valid'] and validation['match_type'] == 'fuzzy':
                return {
                    'original': word,
                    'corrected': validation['suggested_correction'],
                    'correction_needed': True,
                    'confidence': validation['similarity'],
                    'method': 'fuzzy_drug'
                }
        
        # General fuzzy matching
        close_matches = get_close_matches(word_lower, self.medical_terms, n=1, cutoff=0.8)
        if close_matches:
            return {
                'original': word,
                'corrected': close_matches[0],
                'correction_needed': True,
                'confidence': 0.8,
                'method': 'fuzzy_general'
            }
        
        # No correction found
        return {
            'original': word,
            'corrected': word,
            'correction_needed': False,
            'confidence': 0.0,
            'method': 'none'
        }
    
    def correct_text(self, text: str) -> Dict:
        """Correct spelling in text"""
        words = re.findall(r'\b\w+\b', text)
        corrections = []
        corrected_text = text
        
        for word in words:
            correction = self.correct_spelling(word)
            if correction['correction_needed']:
                corrections.append(correction)
                # Replace in text (case-sensitive)
                pattern = re.compile(r'\b' + re.escape(word) + r'\b', re.IGNORECASE)
                corrected_text = pattern.sub(correction['corrected'], corrected_text)
        
        return {
            'original_text': text,
            'corrected_text': corrected_text,
            'corrections': corrections,
            'words_corrected': len(corrections)
        }

# Usage example
if __name__ == "__main__":
    # Initialize validator
    validator = DrugValidator()
    
    # Test validation
    test_drugs = [
        "Amoxicillin",
        "amoxycillin",  # Misspelled
        "Paracetamol", 
        "panadol",      # Brand name
        "metformin",
        "glucophage",   # Brand name
        "unknown_drug"  # Not in database
    ]
    
    print("Drug Validation Results:")
    for drug in test_drugs:
        result = validator.validate_drug(drug)
        print(f"{drug}: {result}")
    
    # Test spelling correction
    corrector = SpellingCorrector(validator)
    
    test_text = "Take amoxycillin 500mg and panadol for pain"
    correction_result = corrector.correct_text(test_text)
    
    print(f"\nSpelling Correction:")
    print(f"Original: {correction_result['original_text']}")
    print(f"Corrected: {correction_result['corrected_text']}")
    print(f"Corrections: {correction_result['corrections']}")
    
    validator.close()
