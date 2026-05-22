"""
NER Models Implementation
BioClinicalBERT and BiLSTM-CRF for medical entity extraction
"""

import torch
import torch.nn as nn
from transformers import (
    AutoTokenizer, AutoModelForTokenClassification,
    TrainingArguments, Trainer, EarlyStoppingCallback
)
from typing import List, Dict, Tuple, Any, Optional
import numpy as np
from sklearn.metrics import classification_report
import json
from pathlib import Path

class BioClinicalBERTNER:
    """BioClinicalBERT model for medical NER"""
    
    def __init__(self, model_name: str = "emilyalsentzer/Bio_ClinicalBERT", num_labels: int = 13):
        self.model_name = model_name
        self.num_labels = num_labels
        self.tokenizer = None
        self.model = None
        self.trainer = None
        self.label_list = None
        
    def load_model(self, model_path: Optional[str] = None):
        """Load pretrained model"""
        if model_path and Path(model_path).exists():
            print(f"Loading model from {model_path}")
            self.tokenizer = AutoTokenizer.from_pretrained(model_path)
            self.model = AutoModelForTokenClassification.from_pretrained(model_path)
        else:
            print(f"Loading pretrained {self.model_name}")
            self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
            self.model = AutoModelForTokenClassification.from_pretrained(
                self.model_name, 
                num_labels=self.num_labels
            )
    
    def prepare_dataset(self, dataset: List[Dict], label_list: List[str]):
        """Prepare dataset for training"""
        self.label_list = label_list
        label2id = {label: i for i, label in enumerate(label_list)}
        
        def tokenize_and_align_labels(examples):
            tokenized_inputs = self.tokenizer(
                examples["tokens"],
                truncation=True,
                is_split_into_words=True,
                padding=True,
                return_tensors="pt"
            )
            
            labels = []
            for i, label in enumerate(examples["ner_tags"]):
                word_ids = tokenized_inputs.word_ids(batch_index=i)
                previous_word_idx = None
                label_ids = []
                
                for word_idx in word_ids:
                    if word_idx is None:
                        label_ids.append(-100)
                    elif word_idx != previous_word_idx:
                        label_ids.append(label[word_idx])
                    else:
                        label_ids.append(-100)
                    previous_word_idx = word_idx
                
                labels.append(label_ids)
            
            tokenized_inputs["labels"] = labels
            return tokenized_inputs
        
        return dataset.map(tokenize_and_align_labels, batched=True)
    
    def train(self, train_dataset, val_dataset, output_dir: str = "results/ner/bioclinical_bert"):
        """Train the model"""
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        training_args = TrainingArguments(
            output_dir=output_dir,
            num_train_epochs=10,
            per_device_train_batch_size=16,
            per_device_eval_batch_size=16,
            warmup_steps=500,
            weight_decay=0.01,
            logging_dir=f"{output_dir}/logs",
            logging_steps=100,
            # Transformers v5 uses eval_strategy/save_strategy.
            eval_strategy="steps",
            eval_steps=500,
            save_strategy="steps",
            save_steps=500,
            load_best_model_at_end=True,
            metric_for_best_model="eval_f1",
            greater_is_better=True,
            learning_rate=5e-5,
        )
        
        def compute_metrics(p):
            predictions, labels = p
            predictions = np.argmax(predictions, axis=2)
            
            true_predictions = [
                [self.label_list[p] for (p, l) in zip(prediction, label) if l != -100]
                for prediction, label in zip(predictions, labels)
            ]
            true_labels = [
                [self.label_list[l] for (p, l) in zip(prediction, label) if l != -100]
                for prediction, label in zip(predictions, labels)
            ]
            
            # Flatten lists
            true_predictions = [item for sublist in true_predictions for item in sublist]
            true_labels = [item for sublist in true_labels for item in sublist]
            
            # Calculate metrics
            report = classification_report(true_labels, true_predictions, output_dict=True, zero_division=0)
            
            return {
                "precision": report["weighted avg"]["precision"],
                "recall": report["weighted avg"]["recall"],
                "f1": report["weighted avg"]["f1-score"],
                "accuracy": report["accuracy"]
            }
        
        # Transformers v5 removed the `tokenizer=` argument from Trainer.__init__.
        self.trainer = Trainer(
            model=self.model,
            args=training_args,
            train_dataset=train_dataset,
            eval_dataset=val_dataset,
            compute_metrics=compute_metrics,
            callbacks=[EarlyStoppingCallback(early_stopping_patience=3)],
        )
        
        print("Starting training...")
        self.trainer.train()
        
        # Save model
        self.trainer.save_model(output_dir)
        self.tokenizer.save_pretrained(output_dir)
        
        print(f"Model saved to {output_dir}")
        
        # Evaluate
        eval_results = self.trainer.evaluate()
        print(f"Evaluation results: {eval_results}")
        
        return eval_results
    
    def predict(self, text: str) -> List[Dict]:
        """Predict entities in text"""
        if not self.model or not self.tokenizer:
            raise ValueError("Model not loaded. Call load_model() first.")
        
        # Tokenize input
        tokens = text.split()
        inputs = self.tokenizer(
            tokens,
            truncation=True,
            is_split_into_words=True,
            return_tensors="pt"
        )
        
        # Get predictions
        with torch.no_grad():
            outputs = self.model(**inputs)
            predictions = torch.argmax(outputs.logits, dim=2)
        
        # Convert predictions to entities
        word_ids = inputs.word_ids()
        entities = []
        current_entity = None
        
        for i, word_idx in enumerate(word_ids):
            if word_idx is None:
                continue
            
            pred_label = self.label_list[predictions[0][i].item()]
            
            if pred_label.startswith('B-'):
                # Start new entity
                if current_entity:
                    entities.append(current_entity)
                current_entity = {
                    "text": tokens[word_idx],
                    "label": pred_label[2:],
                    "start": word_idx,
                    "end": word_idx,
                    "confidence": torch.softmax(outputs.logits[0][i], dim=0)[predictions[0][i]].item()
                }
            elif pred_label.startswith('I-') and current_entity:
                # Continue current entity
                current_entity["text"] += " " + tokens[word_idx]
                current_entity["end"] = word_idx
                current_entity["confidence"] = min(
                    current_entity["confidence"],
                    torch.softmax(outputs.logits[0][i], dim=0)[predictions[0][i]].item()
                )
            else:
                # End current entity
                if current_entity:
                    entities.append(current_entity)
                    current_entity = None
        
        if current_entity:
            entities.append(current_entity)
        
        return entities

    def predict_token_labels(self, text: str) -> List[str]:
        """
        Predict BIO labels aligned to whitespace tokens in `text`.
        Returns a list of label strings with the same length as text.split().
        """
        if not self.model or not self.tokenizer or not self.label_list:
            raise ValueError("Model not loaded. Call load_model() first and set label_list via training/eval.")

        tokens = text.split()
        if not tokens:
            return []

        inputs = self.tokenizer(
            tokens,
            truncation=True,
            is_split_into_words=True,
            return_tensors="pt",
        )

        with torch.no_grad():
            outputs = self.model(**inputs)
            preds = torch.argmax(outputs.logits, dim=2)[0].tolist()

        # Map first sub-token prediction to each word token.
        word_ids = inputs.word_ids(batch_index=0)
        out = ["O"] * len(tokens)
        seen = set()
        for i, word_idx in enumerate(word_ids):
            if word_idx is None:
                continue
            if word_idx in seen:
                continue
            seen.add(word_idx)
            label_id = preds[i]
            if 0 <= label_id < len(self.label_list):
                out[word_idx] = self.label_list[label_id]
        return out

class BiLSTMCRFNER:
    """BiLSTM-CRF model for NER (alternative approach)"""
    
    def __init__(self, vocab_size: int, embedding_dim: int = 100, hidden_dim: int = 256, num_labels: int = 13):
        self.vocab_size = vocab_size
        self.embedding_dim = embedding_dim
        self.hidden_dim = hidden_dim
        self.num_labels = num_labels
        self.model = None
        self.word2idx = {}
        self.label2idx = {}
        self.idx2label = {}
        
    def build_model(self):
        """Build BiLSTM-CRF model"""
        self.model = BiLSTMCRFModel(
            vocab_size=self.vocab_size,
            embedding_dim=self.embedding_dim,
            hidden_dim=self.hidden_dim,
            num_labels=self.num_labels
        )
        return self.model
    
    def train(self, train_dataset, val_dataset, epochs: int = 20):
        """Train BiLSTM-CRF model"""
        # This is a simplified version - full implementation would require
        # proper data preprocessing, optimizer, and training loop
        print("BiLSTM-CRF training not fully implemented - use BioClinicalBERT for production")
        pass

class BiLSTMCRFModel(nn.Module):
    """BiLSTM-CRF model architecture"""
    
    def __init__(self, vocab_size: int, embedding_dim: int, hidden_dim: int, num_labels: int):
        super(BiLSTMCRFModel, self).__init__()
        
        self.embedding = nn.Embedding(vocab_size, embedding_dim)
        self.lstm = nn.LSTM(
            embedding_dim, 
            hidden_dim // 2,
            num_layers=1,
            bidirectional=True,
            batch_first=True
        )
        self.dropout = nn.Dropout(0.1)
        self.classifier = nn.Linear(hidden_dim, num_labels)
        
        # CRF layer would be added here for full implementation
        
    def forward(self, input_ids, attention_mask=None):
        embeddings = self.embedding(input_ids)
        lstm_out, _ = self.lstm(embeddings)
        lstm_out = self.dropout(lstm_out)
        logits = self.classifier(lstm_out)
        return logits

# Model factory
def create_ner_model(model_type: str = "bioclinical_bert", **kwargs):
    """Create NER model based on type"""
    if model_type == "bioclinical_bert":
        return BioClinicalBERTNER(**kwargs)
    elif model_type == "bilstm_crf":
        return BiLSTMCRFNER(**kwargs)
    else:
        raise ValueError(f"Unknown model type: {model_type}")

# Usage example
if __name__ == "__main__":
    # Example usage
    ner_model = BioClinicalBERTNER()
    ner_model.load_model()
    
    # Example prediction
    text = "Tab Amoxicillin 500mg BD for 7 days"
    entities = ner_model.predict(text)
    print(f"Entities: {entities}")
