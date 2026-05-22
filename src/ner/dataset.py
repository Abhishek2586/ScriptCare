"""
NER Dataset Creation and Management
Creates BIO-tagged dataset for medical entity extraction
"""

import json
import pandas as pd
from typing import List, Dict, Tuple, Any
from pathlib import Path
import random
import re

class NERDataset:
    """Creates and manages BIO-tagged NER dataset for medical prescriptions"""
    
    def __init__(self, data_dir: str = "data/ner"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        # Entity types for medical prescriptions
        self.entity_types = {
            'B-DRUG': 'Beginning of drug name',
            'I-DRUG': 'Inside of drug name',
            'B-DOSAGE': 'Beginning of dosage',
            'I-DOSAGE': 'Inside of dosage',
            'B-FREQUENCY': 'Beginning of frequency',
            'I-FREQUENCY': 'Inside of frequency',
            'B-DURATION': 'Beginning of duration',
            'I-DURATION': 'Inside of duration',
            'B-ROUTE': 'Beginning of route',
            'I-ROUTE': 'Inside of route',
            'B-STRENGTH': 'Beginning of strength',
            'I-STRENGTH': 'Inside of strength',
            'O': 'Outside of any entity'
        }
        
        # Sample prescription texts for annotation
        self.sample_prescriptions = [
            {
                "text": "Tab Amoxicillin 500mg BD for 7 days",
                "entities": [
                    [4, 15, "DRUG"],
                    [16, 21, "STRENGTH"],
                    [22, 24, "FREQUENCY"],
                    [29, 30, "DURATION"],
                    [31, 34, "DURATION"]
                ]
            },
            {
                "text": "Cap Paracetamol 650mg TID after food",
                "entities": [
                    [4, 14, "DRUG"],
                    [15, 20, "STRENGTH"],
                    [21, 24, "FREQUENCY"],
                    [25, 35, "ROUTE"]
                ]
            },
            {
                "text": "Syp Ascorbic Acid 100ml OD morning",
                "entities": [
                    [4, 17, "DRUG"],
                    [18, 23, "STRENGTH"],
                    [24, 26, "FREQUENCY"],
                    [27, 33, "FREQUENCY"]
                ]
            },
            {
                "text": "Inj Insulin 10IU SC before meals",
                "entities": [
                    [4, 11, "DRUG"],
                    [12, 16, "STRENGTH"],
                    [17, 19, "ROUTE"],
                    [20, 32, "FREQUENCY"]
                ]
            },
            {
                "text": "Tab Metformin 500mg BD PC for 30 days",
                "entities": [
                    [4, 13, "DRUG"],
                    [14, 19, "STRENGTH"],
                    [20, 22, "FREQUENCY"],
                    [23, 25, "FREQUENCY"],
                    [30, 32, "DURATION"],
                    [33, 36, "DURATION"]
                ]
            }
        ]
        
    def create_bio_tags(self, text: str, entities: List[List]) -> List[str]:
        """Convert entity spans to BIO tags"""
        tokens = text.split()
        tags = ['O'] * len(tokens)
        
        # Create character to token mapping
        char_positions = []
        current_pos = 0
        for token in tokens:
            start_pos = text.find(token, current_pos)
            end_pos = start_pos + len(token)
            char_positions.append((start_pos, end_pos))
            current_pos = end_pos + 1  # +1 for space
        
        # Assign BIO tags
        for entity_start, entity_end, entity_type in entities:
            entity_tokens = []
            for i, (token_start, token_end) in enumerate(char_positions):
                # Check if token overlaps with entity
                if token_start < entity_end and token_end > entity_start:
                    entity_tokens.append(i)
            
            if entity_tokens:
                # First token gets B- tag, rest get I- tags
                tags[entity_tokens[0]] = f'B-{entity_type}'
                for token_idx in entity_tokens[1:]:
                    tags[token_idx] = f'I-{entity_type}'
        
        return tags

    def spans_to_entity_dicts(self, text: str, spans: List[List]) -> List[Dict[str, Any]]:
        """
        Convert span annotations [start, end, TYPE] into dict entities:
        {text, label, start, end}
        """
        out: List[Dict[str, Any]] = []
        for span in spans or []:
            if not isinstance(span, list) or len(span) < 3:
                continue
            start, end, etype = span[0], span[1], span[2]
            try:
                s = int(start)
                e = int(end)
            except Exception:
                continue
            if s < 0 or e <= s or e > len(text):
                continue
            out.append(
                {
                    "text": text[s:e],
                    "label": str(etype),
                    "start": s,
                    "end": e,
                }
            )
        return out
    
    def generate_synthetic_dataset(self, num_samples: int = 1000) -> List[Dict]:
        """Generate synthetic prescription dataset"""
        dataset = []
        
        # Drug names from database
        drug_names = [
            "Amoxicillin", "Paracetamol", "Ascorbic Acid", "Insulin", "Metformin",
            "Ibuprofen", "Omeprazole", "Atorvastatin", "Lisinopril", "Amlodipine",
            "Simvastatin", "Losartan", "Gabapentin", "Sertraline", "Fluoxetine"
        ]
        
        # Strengths
        strengths = ["250mg", "500mg", "650mg", "1000mg", "10IU", "20IU", "100ml", "200ml", "5mg", "10mg"]
        
        # Frequencies
        frequencies = ["OD", "BD", "TID", "QID", "QHS", "PRN", "STAT", "once daily", "twice daily", "three times daily"]
        
        # Routes
        routes = ["PO", "IV", "IM", "SC", "TOP", "INH", "after food", "before meals", "with water"]
        
        # Durations
        durations = ["3 days", "5 days", "7 days", "10 days", "14 days", "30 days", "1 week", "2 weeks"]
        
        # Forms
        forms = ["Tab", "Cap", "Syp", "Inj", "Oint", "Drops", "Spray", "Patch"]
        
        for _ in range(num_samples):
            # Random prescription generation
            form = random.choice(forms)
            drug = random.choice(drug_names)
            strength = random.choice(strengths)
            frequency = random.choice(frequencies)
            route = random.choice(routes)
            duration = random.choice(durations)
            
            # Construct prescription text
            text_parts = [form, drug, strength, frequency]
            if random.random() > 0.5:
                text_parts.append(route)
            if random.random() > 0.3:
                text_parts.extend(["for", duration])
            
            text = " ".join(text_parts)
            
            # Generate entity spans
            entities = self._extract_entities_from_text(text)
            
            dataset.append({
                "text": text,
                "entities": entities
            })
        
        return dataset
    
    def _extract_entities_from_text(self, text: str) -> List[List]:
        """Extract entities from generated text"""
        entities = []
        tokens = text.split()
        current_pos = 0
        
        # Simple pattern matching for entity extraction
        for i, token in enumerate(tokens):
            token_start = text.find(token, current_pos)
            token_end = token_start + len(token)
            current_pos = token_end + 1
            
            # Drug names (simplified - would use actual drug database)
            if any(drug.lower() in token.lower() for drug in ["amoxicillin", "paracetamol", "ascorbic", "insulin", "metformin"]):
                entities.append([token_start, token_end, "DRUG"])
            
            # Strength patterns
            elif re.match(r'\d+(mg|g|mcg|iu|ml)', token.lower()):
                entities.append([token_start, token_end, "STRENGTH"])
            
            # Frequency patterns
            elif token.upper() in ["OD", "BD", "TID", "QID", "QHS", "PRN", "STAT"] or "daily" in token.lower():
                entities.append([token_start, token_end, "FREQUENCY"])
            
            # Route patterns
            elif token.upper() in ["PO", "IV", "IM", "SC", "TOP", "INH"] or "food" in token.lower() or "meals" in token.lower():
                entities.append([token_start, token_end, "ROUTE"])
            
            # Duration patterns
            elif token.isdigit() and i < len(tokens) - 1 and tokens[i+1].lower() in ["days", "day", "week", "weeks"]:
                duration_end = text.find(tokens[i+1], current_pos) + len(tokens[i+1])
                entities.append([token_start, duration_end, "DURATION"])
        
        return entities
    
    def create_dataset_splits(self, dataset: List[Dict], train_ratio: float = 0.8, val_ratio: float = 0.1):
        """Create train/val/test splits"""
        random.shuffle(dataset)
        
        train_size = int(len(dataset) * train_ratio)
        val_size = int(len(dataset) * val_ratio)
        
        train_data = dataset[:train_size]
        val_data = dataset[train_size:train_size + val_size]
        test_data = dataset[train_size + val_size:]
        
        return train_data, val_data, test_data
    
    def save_dataset(self, dataset: List[Dict], filename: str):
        """Save dataset to JSON file"""
        filepath = self.data_dir / filename
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(dataset, f, indent=2, ensure_ascii=False)
        print(f"Dataset saved to {filepath}")
    
    def load_dataset(self, filename: str) -> List[Dict]:
        """Load dataset from JSON file"""
        filepath = self.data_dir / filename
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def convert_to_huggingface_format(self, dataset: List[Dict]) -> List[Dict]:
        """Convert to HuggingFace datasets format"""
        hf_dataset = []
        
        for item in dataset:
            tokens = item["text"].split()
            tags = self.create_bio_tags(item["text"], item["entities"])
            
            hf_dataset.append({
                "tokens": tokens,
                "ner_tags": [self._tag_to_id(tag) for tag in tags],
                "text": item["text"]
            })
        
        return hf_dataset
    
    def _tag_to_id(self, tag: str) -> int:
        """Convert tag string to integer ID"""
        tag_list = list(self.entity_types.keys())
        return tag_list.index(tag)
    
    def get_label_list(self) -> List[str]:
        """Get list of all labels"""
        return list(self.entity_types.keys())
    
    def create_training_dataset(self, num_samples: int = 1000):
        """Create complete training dataset"""
        print("Creating NER dataset...")
        
        # Generate synthetic data
        synthetic_data = self.generate_synthetic_dataset(num_samples)
        
        # Add sample prescriptions
        synthetic_data.extend(self.sample_prescriptions)
        
        # Create splits
        train_data, val_data, test_data = self.create_dataset_splits(synthetic_data)
        
        # Save datasets
        self.save_dataset(train_data, "train_dataset.json")
        self.save_dataset(val_data, "val_dataset.json")
        self.save_dataset(test_data, "test_dataset.json")
        
        # Convert and save in HuggingFace format
        train_hf = self.convert_to_huggingface_format(train_data)
        val_hf = self.convert_to_huggingface_format(val_data)
        test_hf = self.convert_to_huggingface_format(test_data)
        
        self.save_dataset(train_hf, "train_hf.json")
        self.save_dataset(val_hf, "val_hf.json")
        self.save_dataset(test_hf, "test_hf.json")
        
        # Save label list
        with open(self.data_dir / "labels.txt", 'w') as f:
            for label in self.get_label_list():
                f.write(f"{label}\n")
        
        print(f"Dataset creation complete!")
        print(f"Train: {len(train_data)} samples")
        print(f"Val: {len(val_data)} samples")
        print(f"Test: {len(test_data)} samples")
        
        return train_data, val_data, test_data

# Usage example
if __name__ == "__main__":
    ner_dataset = NERDataset()
    train_data, val_data, test_data = ner_dataset.create_training_dataset(1000)
