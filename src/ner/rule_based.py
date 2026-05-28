"""
Rule-based Medical Entity Extraction
Implements regex patterns and heuristic rules for prescription parsing
"""

import re
import json
from typing import List, Dict, Tuple, Any, Optional
from pathlib import Path
try:
    import pandas as pd
    HAS_PANDAS = True
except ImportError:
    HAS_PANDAS = False


class RuleBasedExtractor:
    """Rule-based extraction of medical entities from prescriptions"""
    
    def __init__(self, drug_database_path: str = "data/raw/drug_reference_db.csv"):
        self.drug_database_path = drug_database_path
        self.drug_names = set()
        self.load_drug_database()
        
        # Define regex patterns for different entity types
        self.patterns = {
            'DRUG': [
                r'\b[A-Z][a-z]+(?:[ -][A-Z][a-z]+)*\b',  # Capitalized drug names
                r'\b[A-Z]{2,}\b',  # Abbreviated drug names
            ],
            'STRENGTH': [
                r'\b\d+(?:\.\d+)?\s*(?:mg|g|mcg|µg|iu|ml|l|%)\b',  # Dosage strengths
                r'\b\d+(?:\.\d+)?\s*(?:milligram|gram|microgram|international unit|milliliter|liter)\b',
            ],
            'DOSAGE': [
                r'\b\d+(?:\.\d+)?\s*(?:tab|cap|syrup|inj|ointment|drop|spray|patch)s?\b',
                r'\b\d+(?:\.\d+)?\s*(?:tablet|capsule|syrup|injection|ointment|drop|spray|patch)s?\b',
            ],
            'FREQUENCY': [
                r'\b(?:OD|BD|TID|QID|QHS|PRN|STAT|SOS|HS|Q4H|Q6H|Q8H)\b',  # Medical abbreviations
                r'\b[01]-[01]-[01]\b',  # Indian-style: 1-0-1, 0-0-1, 1-1-1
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
        
        # Medical abbreviations dictionary
        self.abbreviations = {
            'OD': 'once daily',
            'BD': 'twice daily', 
            'TID': 'three times daily',
            'QID': 'four times daily',
            'QHS': 'at bedtime',
            'PRN': 'as needed',
            'SOS': 'as needed',
            'HS': 'at bedtime',
            'STAT': 'immediately',
            'Q4H': 'every 4 hours',
            'Q6H': 'every 6 hours',
            'Q8H': 'every 8 hours',
            'PO': 'by mouth',
            'IV': 'intravenous',
            'IM': 'intramuscular',
            'SC': 'subcutaneous',
            'TOP': 'topical',
            'INH': 'inhaled',
            'SL': 'sublingual',
            'Tab': 'tablet',
            'Cap': 'capsule',
            'Syp': 'syrup',
            'Inj': 'injection',
            'Oint': 'ointment',
            'mg': 'milligrams',
            'g': 'grams',
            'mcg': 'micrograms',
            'µg': 'micrograms',
            'IU': 'international units',
            'ml': 'milliliters',
            'l': 'liters'
        }

        # Avoid treating known non-drug medical abbreviations/forms (e.g., "Tab",
        # "BD") as DRUG entities just because they match the DRUG regex.
        self._non_drug_tokens_upper = {str(k).upper() for k in self.abbreviations.keys()}
        
    def load_drug_database(self):
        """Load drug names from database"""
        try:
            if Path(self.drug_database_path).exists():
                if HAS_PANDAS:
                    df = pd.read_csv(self.drug_database_path)
                    # Extract drug names from various columns
                    for col in ['drug_name', 'name', 'generic_name']:
                        if col in df.columns:
                            self.drug_names.update(df[col].dropna().astype(str).str.lower().tolist())
                else:
                    import csv
                    with open(self.drug_database_path, 'r', encoding='utf-8') as f:
                        reader = csv.DictReader(f)
                        for row in reader:
                            for col in ['drug_name', 'name', 'generic_name']:
                                if col in row and row[col]:
                                    self.drug_names.add(str(row[col]).strip().lower())

                print(f"Loaded {len(self.drug_names)} drug names from database")
            else:
                print(f"Drug database not found at {self.drug_database_path}")
                # Load some common drug names as fallback
                self.drug_names = {
                    'amoxicillin', 'paracetamol', 'ibuprofen', 'aspirin', 'metformin',
                    'insulin', 'atorvastatin', 'lisinopril', 'omeprazole', 'simvastatin',
                    'losartan', 'gabapentin', 'sertraline', 'fluoxetine', 'albuterol',
                    'levothyroxine', 'azithromycin', 'metoprolol', 'hydrochlorothiazide',
                    'furosemide', 'prednisone', 'warfarin', 'digoxin', 'lisinopril'
                }
        except Exception as e:
            print(f"Error loading drug database: {e}")
            self.drug_names = set()
    
    def extract_entities(self, text: str) -> List[Dict]:
        """Extract all entities from text using rule-based patterns"""
        entities = []
        
        # Normalize text
        normalized_text = self.normalize_text(text)
        
        # Extract each entity type
        for entity_type, patterns in self.patterns.items():
            for pattern in patterns:
                matches = re.finditer(pattern, normalized_text, re.IGNORECASE)
                
                for match in matches:
                    entity_text = match.group().strip()
                    start_pos = match.start()
                    end_pos = match.end()
                    
                    # Validate and filter entities
                    if self.is_valid_entity(entity_text, entity_type, normalized_text):
                        entity = {
                            'text': entity_text,
                            'label': entity_type,
                            'start': start_pos,
                            'end': end_pos,
                            'confidence': self.calculate_confidence(entity_text, entity_type),
                            'extraction_method': 'rule_based'
                        }
                        entities.append(entity)
        
        # Remove overlapping entities (keep higher confidence)
        entities = self.remove_overlaps(entities)
        
        # Post-processing and validation
        entities = self.post_process_entities(entities, normalized_text)
        
        return entities
    
    def normalize_text(self, text: str) -> str:
        """Normalize text for better extraction"""
        # Replace common variations
        replacements = {
            '×': 'x',
            '·': '.',
            '–': '-',
            '—': '-',
            '"': '',
            "'": '',
            '  ': ' ',
            '\t': ' ',
            '\n': ' '
        }
        
        for old, new in replacements.items():
            text = text.replace(old, new)
        
        return text.strip()
    
    def is_valid_entity(self, entity_text: str, entity_type: str, full_text: str) -> bool:
        """Validate extracted entities"""
        entity_text_lower = entity_text.lower()
        
        if entity_type == 'DRUG':
            # Check if it's in our drug database or looks like a drug name
            # First: reject tokens that are known to be forms/frequencies/routes
            # to prevent false positives like "Tab" or "BD".
            if entity_text.upper() in self._non_drug_tokens_upper:
                return False

            if entity_text_lower in self.drug_names:
                return True
            # Check for common drug name patterns
            if re.match(r'^[A-Z][a-z]+(?:[ -][A-Z][a-z]+)*$', entity_text):
                return True
            return False
            
        elif entity_type == 'STRENGTH':
            # Must have a number and unit
            return bool(re.match(r'\d+(?:\.\d+)?\s*(?:mg|g|mcg|µg|iu|ml|l|%)', entity_text_lower))
            
        elif entity_type == 'FREQUENCY':
            # Check if it's a known medical abbreviation or frequency pattern
            if entity_text.upper() in self.abbreviations:
                return True
            return any(keyword in entity_text_lower for keyword in ['daily', 'hour', 'time', 'morning', 'evening'])
            
        elif entity_type == 'DURATION':
            # Must have a number and time unit
            return bool(re.match(r'\d+\s*(?:day|week|month|year|d|w|m|y)', entity_text_lower))
            
        elif entity_type == 'ROUTE':
            # Check if it's a known route abbreviation or contains route keywords
            if entity_text.upper() in self.abbreviations:
                return True
            return any(keyword in entity_text_lower for keyword in ['oral', 'injection', 'cream', 'ointment', 'drop', 'spray'])
        
        return True
    
    def calculate_confidence(self, entity_text: str, entity_type: str) -> float:
        """Calculate confidence score for extracted entity"""
        base_confidence = 0.5
        
        if entity_type == 'DRUG':
            if entity_text.lower() in self.drug_names:
                base_confidence = 0.95
            elif re.match(r'^[A-Z][a-z]+(?:[ -][A-Z][a-z]+)*$', entity_text):
                base_confidence = 0.8
            else:
                base_confidence = 0.6
                
        elif entity_type == 'STRENGTH':
            if re.match(r'^\d+(?:\.\d+)?\s*(?:mg|g|mcg|µg|iu|ml|l)$', entity_text.lower()):
                base_confidence = 0.9
            else:
                base_confidence = 0.7
                
        elif entity_type == 'FREQUENCY':
            if entity_text.upper() in ['OD', 'BD', 'TID', 'QID', 'QHS']:
                base_confidence = 0.95
            elif 'daily' in entity_text.lower():
                base_confidence = 0.85
            else:
                base_confidence = 0.7
                
        elif entity_type == 'DURATION':
            if re.match(r'^\d+\s*(?:days?|weeks?)$', entity_text.lower()):
                base_confidence = 0.9
            else:
                base_confidence = 0.7
                
        elif entity_type == 'ROUTE':
            if entity_text.upper() in ['PO', 'IV', 'IM', 'SC', 'TOP']:
                base_confidence = 0.95
            else:
                base_confidence = 0.8
        
        return min(base_confidence, 1.0)
    
    def remove_overlaps(self, entities: List[Dict]) -> List[Dict]:
        """Remove overlapping entities, keep higher confidence ones"""
        if not entities:
            return entities
        
        # Sort by confidence (descending) and then by start position
        entities.sort(key=lambda x: (-x['confidence'], x['start']))
        
        filtered_entities = []
        occupied_ranges = []
        
        for entity in entities:
            entity_range = range(entity['start'], entity['end'])
            
            # Check if this entity overlaps with any already selected entity
            overlap = False
            for occupied_range in occupied_ranges:
                if set(entity_range).intersection(occupied_range):
                    overlap = True
                    break
            
            if not overlap:
                filtered_entities.append(entity)
                occupied_ranges.append(entity_range)
        
        # Sort by start position for final output
        filtered_entities.sort(key=lambda x: x['start'])
        
        return filtered_entities
    
    def post_process_entities(self, entities: List[Dict], text: str) -> List[Dict]:
        """Post-process entities to improve accuracy"""
        processed_entities = []
        
        for entity in entities:
            # Expand abbreviations
            if entity['text'].upper() in self.abbreviations:
                entity['expanded_form'] = self.abbreviations[entity['text'].upper()]
            
            # Normalize drug names
            if entity['label'] == 'DRUG':
                entity['normalized_text'] = entity['text'].lower().strip()
            
            # Add additional context
            entity['context'] = self.get_context(text, entity['start'], entity['end'])
            
            processed_entities.append(entity)
        
        return processed_entities
    
    def get_context(self, text: str, start: int, end: int, window: int = 20) -> str:
        """Get context around entity"""
        context_start = max(0, start - window)
        context_end = min(len(text), end + window)
        return text[context_start:context_end].strip()
    
    def extract_structured_prescription(self, text: str) -> Dict:
        """Extract structured prescription information"""
        entities = self.extract_entities(text)
        
        structured = {
            'raw_text': text,
            'entities': entities,
            'medications': []
        }
        
        # Group entities by medication
        medications = self.group_entities_by_medication(entities)
        structured['medications'] = medications
        
        return structured
    
    def group_entities_by_medication(self, entities: List[Dict]) -> List[Dict]:
        """Group entities into logical medication units"""
        medications = []
        current_med = {}
        
        for entity in entities:
            if entity['label'] == 'DRUG':
                # Start new medication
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
                # Add to current medication
                if entity['label'] in ['STRENGTH', 'DOSAGE', 'FREQUENCY', 'DURATION', 'ROUTE']:
                    current_med[entity['label'].lower()] = entity
        
        # Add last medication
        if current_med:
            medications.append(current_med)
        
        return medications

# Usage example
if __name__ == "__main__":
    extractor = RuleBasedExtractor()
    
    # Test examples
    test_prescriptions = [
        "Tab Amoxicillin 500mg BD for 7 days",
        "Cap Paracetamol 650mg TID after food",
        "Inj Insulin 10IU SC before meals for 30 days",
        "Syp Ascorbic Acid 100ml OD morning"
    ]
    
    for prescription in test_prescriptions:
        result = extractor.extract_structured_prescription(prescription)
        print(f"Prescription: {prescription}")
        print(f"Entities: {len(result['entities'])}")
        print(f"Medications: {len(result['medications'])}")
        print("-" * 50)
