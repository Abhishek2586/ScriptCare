"""
Confidence Scoring System for NER
Multi-dimensional confidence calculation for extracted medical entities
"""

import numpy as np
from typing import List, Dict, Tuple, Any, Optional
import re
try:
    from sklearn.feature_extraction.text import TfidfVectorizer  # type: ignore
except Exception:  # pragma: no cover
    TfidfVectorizer = None  # type: ignore
import math

class ConfidenceScorer:
    """Multi-dimensional confidence scoring for medical entities"""
    
    def __init__(self, drug_validator=None):
        self.drug_validator = drug_validator
        self.tfidf_vectorizer = (
            TfidfVectorizer(ngram_range=(1, 2), stop_words='english') if TfidfVectorizer else None
        )
        self.medical_context_words = self.load_medical_context()
        self.confidence_weights = {
            'extraction_confidence': 0.3,
            'validation_confidence': 0.25,
            'context_confidence': 0.2,
            'pattern_confidence': 0.15,
            'consistency_confidence': 0.1
        }
    
    def load_medical_context(self) -> set:
        """Load medical context words for context scoring"""
        return {
            # Drug-related
            'tablet', 'capsule', 'syrup', 'injection', 'ointment', 'cream', 'gel',
            'drop', 'drops', 'spray', 'inhaler', 'patch', 'suppository', 'liquid',
            'powder', 'solution', 'suspension', 'emulsion', 'lotion',
            
            # Dosage-related
            'take', 'give', 'administer', 'apply', 'use', 'consume', 'swallow',
            'inject', 'rub', 'spread', 'inhale', 'insert', 'place',
            
            # Frequency-related
            'daily', 'day', 'hour', 'week', 'month', 'time', 'times', 'once',
            'twice', 'three', 'four', 'every', 'each', 'regular', 'as',
            
            # Route-related
            'mouth', 'oral', 'stomach', 'skin', 'vein', 'muscle', 'nose', 'lung',
            'eye', 'ear', 'rectal', 'vaginal', 'topical', 'local', 'systemic',
            
            # Medical context
            'prescription', 'medicine', 'medication', 'drug', 'pharmacy', 'doctor',
            'physician', 'patient', 'treatment', 'therapy', 'dose', 'dosage',
            'strength', 'duration', 'course', 'regimen', 'schedule'
        }
    
    def calculate_overall_confidence(self, entity: Dict, context: str, all_entities: List[Dict]) -> float:
        """Calculate overall confidence score for an entity"""
        
        # Individual confidence scores
        extraction_conf = self.calculate_extraction_confidence(entity)
        validation_conf = self.calculate_validation_confidence(entity)
        context_conf = self.calculate_context_confidence(entity, context)
        pattern_conf = self.calculate_pattern_confidence(entity)
        consistency_conf = self.calculate_consistency_confidence(entity, all_entities)
        
        # Weighted combination
        overall_confidence = (
            self.confidence_weights['extraction_confidence'] * extraction_conf +
            self.confidence_weights['validation_confidence'] * validation_conf +
            self.confidence_weights['context_confidence'] * context_conf +
            self.confidence_weights['pattern_confidence'] * pattern_conf +
            self.confidence_weights['consistency_confidence'] * consistency_conf
        )
        
        return min(overall_confidence, 1.0)
    
    def calculate_extraction_confidence(self, entity: Dict) -> float:
        """Confidence based on extraction method and raw confidence"""
        base_confidence = entity.get('confidence', 0.5)
        
        # Boost based on extraction method
        extraction_method = entity.get('extraction_method', 'unknown')
        method_boosts = {
            'bioclinical_bert': 0.1,
            'bilstm_crf': 0.05,
            'rule_based': 0.0,
            'unknown': -0.1
        }
        
        boost = method_boosts.get(extraction_method, 0.0)
        return min(base_confidence + boost, 1.0)
    
    def calculate_validation_confidence(self, entity: Dict) -> float:
        """Confidence based on validation against drug database"""
        if entity['label'] != 'DRUG':
            return 0.8  # Non-drug entities get moderate confidence
        
        if not self.drug_validator:
            return 0.7  # No validator available
        
        validation_result = self.drug_validator.validate_drug(entity['text'])
        
        if validation_result['valid']:
            if validation_result['match_type'] == 'exact':
                return 0.95
            elif validation_result['match_type'] == 'fuzzy':
                return validation_result['similarity']
        else:
            return 0.3  # Invalid drug gets low confidence
        
        return 0.5
    
    def calculate_context_confidence(self, entity: Dict, context: str) -> float:
        """Confidence based on surrounding medical context"""
        if not context:
            return 0.5
        
        # Count medical words in context
        context_words = re.findall(r'\b\w+\b', context.lower())
        medical_words_count = sum(1 for word in context_words if word in self.medical_context_words)
        
        # Calculate context score
        if len(context_words) == 0:
            return 0.5
        
        medical_ratio = medical_words_count / len(context_words)
        
        # Boost for strong medical context
        if medical_ratio > 0.3:
            return 0.9
        elif medical_ratio > 0.2:
            return 0.8
        elif medical_ratio > 0.1:
            return 0.7
        else:
            return 0.6
    
    def calculate_pattern_confidence(self, entity: Dict) -> float:
        """Confidence based on pattern matching"""
        entity_text = entity['text']
        entity_type = entity['label']
        
        # Pattern-based confidence scores
        pattern_scores = {
            'DRUG': self._check_drug_pattern(entity_text),
            'STRENGTH': self._check_strength_pattern(entity_text),
            'DOSAGE': self._check_dosage_pattern(entity_text),
            'FREQUENCY': self._check_frequency_pattern(entity_text),
            'DURATION': self._check_duration_pattern(entity_text),
            'ROUTE': self._check_route_pattern(entity_text)
        }
        
        return pattern_scores.get(entity_type, 0.5)
    
    def _check_drug_pattern(self, text: str) -> float:
        """Check if text follows drug name patterns"""
        text_lower = text.lower()
        
        # Exact match in drug database
        if self.drug_validator and text_lower in self.drug_validator.drug_names:
            return 0.95
        
        # Capitalized drug name pattern
        if re.match(r'^[A-Z][a-z]+(?:[ -][A-Z][a-z]+)*$', text):
            return 0.8
        
        # Contains drug-like suffixes
        drug_suffixes = ['in', 'ol', 'ine', 'one', 'ide', 'ine', 'pril', 'sartan', 'statin', 'tinib']
        if any(text_lower.endswith(suffix) for suffix in drug_suffixes):
            return 0.7
        
        # Generic drug-like pattern
        if re.match(r'^[A-Za-z]+$', text) and len(text) > 3:
            return 0.6
        
        return 0.3
    
    def _check_strength_pattern(self, text: str) -> float:
        """Check if text follows strength patterns"""
        # Standard strength pattern: number + unit
        if re.match(r'^\d+(?:\.\d+)?\s*(?:mg|g|mcg|µg|iu|ml|l|%)\s*$', text.lower()):
            return 0.95
        
        # Number with expanded unit
        if re.match(r'^\d+(?:\.\d+)?\s*(?:milligram|gram|microgram|international unit|milliliter|liter)\s*$', text.lower()):
            return 0.9
        
        # Just number (less confident)
        if re.match(r'^\d+(?:\.\d+)?\s*$', text):
            return 0.5
        
        return 0.2
    
    def _check_dosage_pattern(self, text: str) -> float:
        """Check if text follows dosage patterns"""
        # Standard dosage pattern: number + form
        if re.match(r'^\d+(?:\.\d+)?\s*(?:tab|cap|syrup|inj|ointment|drop|spray|patch)s?\s*$', text.lower()):
            return 0.95
        
        # Expanded form
        if re.match(r'^\d+(?:\.\d+)?\s*(?:tablet|capsule|syrup|injection|ointment|drop|spray|patch)s?\s*$', text.lower()):
            return 0.9
        
        return 0.3
    
    def _check_frequency_pattern(self, text: str) -> float:
        """Check if text follows frequency patterns"""
        text_upper = text.upper()
        text_lower = text.lower()
        
        # Standard medical abbreviations
        if text_upper in ['OD', 'BD', 'TID', 'QID', 'QHS', 'PRN', 'STAT', 'Q4H', 'Q6H', 'Q8H']:
            return 0.95
        
        # Frequency with numbers
        if re.match(r'^\d+\s*(?:times?|hourly|daily|weekly|monthly)\s*$', text_lower):
            return 0.9
        
        # Time-based patterns
        if re.match(r'^(?:once|twice|three|four|five|six)\s+(?:daily|day|week|month)\s*$', text_lower):
            return 0.85
        
        # Meal-related patterns
        if any(keyword in text_lower for keyword in ['before', 'after', 'with', 'food', 'meals', 'breakfast', 'lunch', 'dinner']):
            return 0.8
        
        return 0.4
    
    def _check_duration_pattern(self, text: str) -> float:
        """Check if text follows duration patterns"""
        # Standard duration: number + unit
        if re.match(r'^\d+\s*(?:days?|weeks?|months?|years?)\s*$', text.lower()):
            return 0.95
        
        # Abbreviated duration
        if re.match(r'^\d+\s*(?:d|w|m|y)\s*$', text.lower()):
            return 0.9
        
        # Duration with "for"
        if re.match(r'^for\s+\d+\s*(?:days?|weeks?)\s*$', text.lower()):
            return 0.9
        
        return 0.3
    
    def _check_route_pattern(self, text: str) -> float:
        """Check if text follows route patterns"""
        text_upper = text.upper()
        text_lower = text.lower()
        
        # Standard medical abbreviations
        if text_upper in ['PO', 'IV', 'IM', 'SC', 'TOP', 'INH', 'SL', 'PR', 'NG']:
            return 0.95
        
        # Full route names
        if text_lower in ['oral', 'intravenous', 'intramuscular', 'subcutaneous', 'topical', 'inhaled', 'sublingual', 'rectal', 'vaginal']:
            return 0.9
        
        # Route descriptions
        if any(keyword in text_lower for keyword in ['by mouth', 'injection', 'cream', 'ointment', 'drops', 'spray', 'on skin']):
            return 0.8
        
        return 0.4
    
    def calculate_consistency_confidence(self, entity: Dict, all_entities: List[Dict]) -> float:
        """Confidence based on consistency with other entities"""
        if not all_entities:
            return 0.5
        
        # Count entities of same type
        same_type_entities = [e for e in all_entities if e['label'] == entity['label']]
        
        # Boost if there are multiple entities of same type (consistency)
        if len(same_type_entities) > 1:
            return 0.8
        
        # Check for logical entity combinations
        if self._has_logical_combination(entity, all_entities):
            return 0.85
        
        return 0.6
    
    def _has_logical_combination(self, entity: Dict, all_entities: List[Dict]) -> bool:
        """Check if entity has logical combinations with other entities"""
        entity_types = {e['label'] for e in all_entities}
        
        # Drug should have strength, frequency, etc.
        if entity['label'] == 'DRUG':
            medical_entities = {'STRENGTH', 'DOSAGE', 'FREQUENCY', 'DURATION', 'ROUTE'}
            return bool(entity_types & medical_entities)
        
        # Strength should be associated with drug
        if entity['label'] == 'STRENGTH':
            return 'DRUG' in entity_types
        
        # Frequency should be associated with drug
        if entity['label'] == 'FREQUENCY':
            return 'DRUG' in entity_types
        
        return False
    
    def score_entities(self, entities: List[Dict], context: str) -> List[Dict]:
        """Score all entities with confidence metrics"""
        scored_entities = []
        
        for entity in entities:
            # Calculate individual confidence scores
            extraction_conf = self.calculate_extraction_confidence(entity)
            validation_conf = self.calculate_validation_confidence(entity)
            context_conf = self.calculate_context_confidence(entity, context)
            pattern_conf = self.calculate_pattern_confidence(entity)
            consistency_conf = self.calculate_consistency_confidence(entity, entities)
            
            # Calculate overall confidence
            overall_confidence = (
                self.confidence_weights['extraction_confidence'] * extraction_conf +
                self.confidence_weights['validation_confidence'] * validation_conf +
                self.confidence_weights['context_confidence'] * context_conf +
                self.confidence_weights['pattern_confidence'] * pattern_conf +
                self.confidence_weights['consistency_confidence'] * consistency_conf
            )
            
            # Add confidence details to entity
            scored_entity = entity.copy()
            scored_entity.update({
                'overall_confidence': min(overall_confidence, 1.0),
                'confidence_breakdown': {
                    'extraction_confidence': extraction_conf,
                    'validation_confidence': validation_conf,
                    'context_confidence': context_conf,
                    'pattern_confidence': pattern_conf,
                    'consistency_confidence': consistency_conf
                }
            })
            
            scored_entities.append(scored_entity)
        
        return scored_entities
    
    def filter_by_confidence(self, entities: List[Dict], threshold: float = 0.7) -> List[Dict]:
        """Filter entities by confidence threshold"""
        return [entity for entity in entities if entity.get('overall_confidence', 0) >= threshold]
    
    def rank_entities(self, entities: List[Dict]) -> List[Dict]:
        """Rank entities by confidence"""
        return sorted(entities, key=lambda x: x.get('overall_confidence', 0), reverse=True)

# Usage example
if __name__ == "__main__":
    # Example usage
    scorer = ConfidenceScorer()
    
    sample_entities = [
        {
            'text': 'Amoxicillin',
            'label': 'DRUG',
            'confidence': 0.9,
            'extraction_method': 'rule_based'
        },
        {
            'text': '500mg',
            'label': 'STRENGTH',
            'confidence': 0.95,
            'extraction_method': 'rule_based'
        },
        {
            'text': 'BD',
            'label': 'FREQUENCY',
            'confidence': 0.8,
            'extraction_method': 'rule_based'
        }
    ]
    
    context = "Take Tab Amoxicillin 500mg BD for 7 days"
    
    scored_entities = scorer.score_entities(sample_entities, context)
    
    print("Scored Entities:")
    for entity in scored_entities:
        print(f"{entity['text']} ({entity['label']}): {entity['overall_confidence']:.3f}")
        print(f"  Breakdown: {entity['confidence_breakdown']}")
