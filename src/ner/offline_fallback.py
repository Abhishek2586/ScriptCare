"""
Offline Fallback for NER when models are unavailable
Uses only rule-based methods and local data
"""

import re
import json
from typing import List, Dict, Any, Optional
from pathlib import Path
try:
    import pandas as pd
    HAS_PANDAS = True
except ImportError:
    HAS_PANDAS = False


class OfflineNERFallback:
    """Fallback NER system that works without downloading external models"""
    
    def __init__(self, drug_database_path: str = "data/raw/drug_reference_db.csv"):
        self.drug_names = set()
        self.load_local_data()
        
        # Enhanced regex patterns for offline use
        self.patterns = {
            'DRUG': [
                r'\b[A-Z][a-z]+(?:[ -][A-Z][a-z]+)*\b',  # Capitalized drug names
                r'\b[A-Z]{2,}\b',  # Abbreviated drug names
            ],
            'STRENGTH': [
                r'\b\d+(?:\.\d+)?\s*(?:mg|g|mcg|µg|iu|ml|l|%)\b',
                r'\b\d+(?:\.\d+)?\s*(?:milligram|gram|microgram|international unit|milliliter|liter)\b',
            ],
            'DOSAGE': [
                r'\b\d+(?:\.\d+)?\s*(?:tab|cap|syrup|inj|ointment|drop|spray|patch)s?\b',
                r'\b\d+(?:\.\d+)?\s*(?:tablet|capsule|syrup|injection|ointment|drop|spray|patch)s?\b',
            ],
            'FREQUENCY': [
                r'\b(?:OD|BD|TID|QID|QHS|PRN|STAT|Q4H|Q6H|Q8H)\b',
                r'\b(?:once|twice|three|four|five|six)\s+(?:daily|day)\b',
                r'\b(?:every|q)\s*\d*\s*(?:hours|hrs|hour)\b',
                r'\b(?:morning|afternoon|evening|night|bedtime)\b',
                r'\b(?:before|after)\s+(?:meals|food|breakfast|lunch|dinner)\b',
            ],
            'DURATION': [
                r'\b\d+\s*(?:days?|weeks?|months?|years?)\b',
                r'\b\d+\s*(?:d|w|m|y)\b',
                r'\b(?:for|continue)\s+\d+\s*(?:days?|weeks?)\b',
            ],
            'ROUTE': [
                r'\b(?:PO|IV|IM|SC|TOP|INH|SL|PR|NG|rectal|vaginal)\b',
                r'\b(?:oral|intravenous|intramuscular|subcutaneous|topical|inhaled|sublingual|rectal)\b',
                r'\b(?:by\s+mouth|injection|cream|ointment|drops|spray)\b',
            ]
        }
        
        # Medical abbreviations
        self.abbreviations = {
            'OD': 'once daily', 'BD': 'twice daily', 'TID': 'three times daily',
            'QID': 'four times daily', 'QHS': 'at bedtime', 'PRN': 'as needed',
            'STAT': 'immediately', 'PO': 'by mouth', 'IV': 'intravenous',
            'IM': 'intramuscular', 'SC': 'subcutaneous', 'TOP': 'topical'
        }
        
        # Common drug names (fallback list)
        self.common_drugs = {
            'amoxicillin', 'paracetamol', 'ibuprofen', 'aspirin', 'metformin',
            'insulin', 'atorvastatin', 'lisinopril', 'omeprazole', 'simvastatin',
            'losartan', 'gabapentin', 'sertraline', 'fluoxetine', 'albuterol',
            'levothyroxine', 'azithromycin', 'metoprolol', 'hydrochlorothiazide',
            'furosemide', 'prednisone', 'warfarin', 'digoxin'
        }
    
    def load_local_data(self):
        """Load drug names from local CSV files"""
        csv_files = [
            "data/raw/drug_reference_db.csv",
            "data/raw/drugbank/drugbank_vocabulary.csv",
            "data/raw/drugbank/drug_names.csv"
        ]
        
        for csv_file in csv_files:
            if Path(csv_file).exists():
                try:
                    if HAS_PANDAS:
                        df = pd.read_csv(csv_file)
                        for col in ['drug_name', 'name', 'generic_name']:
                            if col in df.columns:
                                self.drug_names.update(df[col].dropna().astype(str).str.lower().tolist())
                    else:
                        import csv
                        with open(csv_file, 'r', encoding='utf-8') as f:
                            reader = csv.DictReader(f)
                            for row in reader:
                                for col in ['drug_name', 'name', 'generic_name']:
                                    if col in row and row[col]:
                                        self.drug_names.add(str(row[col]).strip().lower())
                except Exception as e:
                    print(f"Could not load {csv_file}: {e}")
    
    def extract_entities(self, text: str) -> List[Dict]:
        """Extract entities using only rule-based methods"""
        entities = []
        
        # Normalize text
        normalized_text = text.strip()
        
        # Extract each entity type
        for entity_type, patterns in self.patterns.items():
            for pattern in patterns:
                matches = re.finditer(pattern, normalized_text, re.IGNORECASE)
                
                for match in matches:
                    entity_text = match.group().strip()
                    start_pos = match.start()
                    end_pos = match.end()
                    
                    # Validate entities
                    if self.is_valid_entity(entity_text, entity_type):
                        entity = {
                            'text': entity_text,
                            'label': entity_type,
                            'start': start_pos,
                            'end': end_pos,
                            'confidence': self.calculate_confidence(entity_text, entity_type),
                            'extraction_method': 'offline_rule_based'
                        }
                        entities.append(entity)
        
        # Remove overlaps
        entities = self.remove_overlaps(entities)
        
        return entities
    
    def is_valid_entity(self, entity_text: str, entity_type: str) -> bool:
        """Validate extracted entities"""
        entity_text_lower = entity_text.lower()
        
        if entity_type == 'DRUG':
            # Check against drug database
            if entity_text_lower in self.drug_names:
                return True
            # Check common drugs
            if entity_text_lower in self.common_drugs:
                return True
            # Check drug name pattern
            if re.match(r'^[A-Z][a-z]+(?:[ -][A-Z][a-z]+)*$', entity_text):
                return True
            return False
            
        elif entity_type == 'STRENGTH':
            return bool(re.match(r'\d+(?:\.\d+)?\s*(?:mg|g|mcg|µg|iu|ml|l|%)', entity_text_lower))
            
        elif entity_type == 'FREQUENCY':
            return (entity_text.upper() in self.abbreviations or 
                   any(keyword in entity_text_lower for keyword in ['daily', 'hour', 'time', 'morning', 'evening']))
            
        elif entity_type == 'DURATION':
            return bool(re.match(r'\d+\s*(?:day|week|month|year|d|w|m|y)', entity_text_lower))
            
        elif entity_type == 'ROUTE':
            return (entity_text.upper() in self.abbreviations or 
                   any(keyword in entity_text_lower for keyword in ['oral', 'injection', 'cream', 'ointment', 'drop', 'spray']))
        
        return True
    
    def calculate_confidence(self, entity_text: str, entity_type: str) -> float:
        """Calculate confidence score"""
        base_confidence = 0.7  # Higher base confidence for offline mode
        
        if entity_type == 'DRUG':
            if entity_text.lower() in self.drug_names:
                return 0.9
            elif entity_text.lower() in self.common_drugs:
                return 0.85
            elif re.match(r'^[A-Z][a-z]+(?:[ -][A-Z][a-z]+)*$', entity_text):
                return 0.8
            else:
                return 0.6
                
        elif entity_type == 'STRENGTH':
            if re.match(r'^\d+(?:\.\d+)?\s*(?:mg|g|mcg|µg|iu|ml|l)$', entity_text.lower()):
                return 0.9
            else:
                return 0.7
                
        elif entity_type == 'FREQUENCY':
            if entity_text.upper() in ['OD', 'BD', 'TID', 'QID', 'QHS']:
                return 0.95
            elif 'daily' in entity_text.lower():
                return 0.85
            else:
                return 0.7
        
        return base_confidence
    
    def remove_overlaps(self, entities: List[Dict]) -> List[Dict]:
        """Remove overlapping entities"""
        if not entities:
            return entities
        
        # Sort by confidence (descending)
        entities.sort(key=lambda x: x['confidence'], reverse=True)
        
        filtered_entities = []
        occupied_ranges = []
        
        for entity in entities:
            entity_range = range(entity['start'], entity['end'])
            
            # Check overlap
            overlap = False
            for occupied_range in occupied_ranges:
                if set(entity_range).intersection(occupied_range):
                    overlap = True
                    break
            
            if not overlap:
                filtered_entities.append(entity)
                occupied_ranges.append(entity_range)
        
        # Sort by start position
        filtered_entities.sort(key=lambda x: x['start'])
        return filtered_entities
    
    def expand_abbreviations(self, text: str) -> str:
        """Expand medical abbreviations"""
        words = text.split()
        expanded_words = []
        
        for word in words:
            word_upper = word.upper()
            if word_upper in self.abbreviations:
                expanded_words.append(self.abbreviations[word_upper])
            else:
                expanded_words.append(word)
        
        return ' '.join(expanded_words)
    
    def process_prescription(self, text: str) -> Dict:
        """Process complete prescription text"""
        # Extract entities
        entities = self.extract_entities(text)
        
        # Expand abbreviations
        expanded_text = self.expand_abbreviations(text)
        
        # Group entities by medication
        medications = self.group_entities_by_medication(entities)
        
        return {
            'original_text': text,
            'expanded_text': expanded_text,
            'entities': entities,
            'medications': medications,
            'processing_method': 'offline_fallback',
            'model_status': 'unavailable'
        }
    
    def group_entities_by_medication(self, entities: List[Dict]) -> List[Dict]:
        """Group entities into medication units"""
        medications = []
        current_med = {}
        
        for entity in entities:
            if entity['label'] == 'DRUG':
                if current_med:
                    medications.append(current_med)
                current_med = {
                    'drug': entity,
                    'strength': None,
                    'dosage': None,
                    'frequency': None,
                    'duration': None,
                    'route': None
                }
            elif current_med:
                if entity['label'] in ['STRENGTH', 'DOSAGE', 'FREQUENCY', 'DURATION', 'ROUTE']:
                    current_med[entity['label'].lower()] = entity
        
        if current_med:
            medications.append(current_med)
        
        return medications

# Usage example
if __name__ == "__main__":
    # Test offline fallback
    ner = OfflineNERFallback()
    
    test_prescriptions = [
        "Tab Amoxicillin 500mg BD for 7 days",
        "Cap Paracetamol 650mg TID after food",
        "Inj Insulin 10IU SC before meals"
    ]
    
    for prescription in test_prescriptions:
        result = ner.process_prescription(prescription)
        print(f"Prescription: {prescription}")
        print(f"Entities found: {len(result['entities'])}")
        print(f"Medications: {len(result['medications'])}")
        print("-" * 50)
