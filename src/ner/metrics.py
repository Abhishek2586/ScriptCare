"""
NER Evaluation Metrics and Testing
Entity-level F1 score, confusion matrix, and error analysis
"""

import numpy as np
import pandas as pd
from typing import List, Dict, Tuple, Any, Optional
from sklearn.metrics import classification_report, confusion_matrix, f1_score, precision_score, recall_score
import matplotlib.pyplot as plt
import seaborn as sns
from collections import defaultdict, Counter
import json
from pathlib import Path

class NERMetricCalculator:
    """Calculate and analyze NER metrics"""
    
    def __init__(self, entity_types: List[str] = None):
        if entity_types is None:
            entity_types = ['DRUG', 'STRENGTH', 'DOSAGE', 'FREQUENCY', 'DURATION', 'ROUTE']
        self.entity_types = entity_types
        self.metrics_history = []
    
    def extract_entities_for_comparison(self, predictions: List[Dict], ground_truth: List[Dict]) -> Tuple[List[Dict], List[Dict]]:
        """Extract entities for comparison, handling partial matches"""
        pred_entities = []
        true_entities = []
        
        # Convert predictions to standard format
        for pred in predictions:
            pred_entities.append({
                'text': pred['text'],
                'label': pred['label'],
                'start': pred.get('start', 0),
                'end': pred.get('end', len(pred['text'])),
                'confidence': pred.get('confidence', 0.0)
            })
        
        # Convert ground truth to standard format
        for true in ground_truth:
            true_entities.append({
                'text': true['text'],
                'label': true['label'],
                'start': true.get('start', 0),
                'end': true.get('end', len(true['text'])),
                'confidence': 1.0  # Ground truth is always confident
            })
        
        return pred_entities, true_entities
    
    def calculate_entity_level_metrics(self, predictions: List[Dict], ground_truth: List[Dict]) -> Dict:
        """Calculate entity-level precision, recall, F1"""
        pred_entities, true_entities = self.extract_entities_for_comparison(predictions, ground_truth)
        
        # Calculate matches
        matches = self.find_matches(pred_entities, true_entities)
        
        # Calculate metrics for each entity type
        metrics = {}
        overall_tp = overall_fp = overall_fn = 0
        
        for entity_type in self.entity_types:
            tp = len(matches[entity_type])
            fp = len([e for e in pred_entities if e['label'] == entity_type]) - tp
            fn = len([e for e in true_entities if e['label'] == entity_type]) - tp
            
            precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
            recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
            f1 = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0
            
            metrics[entity_type] = {
                'precision': precision,
                'recall': recall,
                'f1': f1,
                'true_positives': tp,
                'false_positives': fp,
                'false_negatives': fn,
                'support': len([e for e in true_entities if e['label'] == entity_type])
            }
            
            overall_tp += tp
            overall_fp += fp
            overall_fn += fn
        
        # Overall metrics
        overall_precision = overall_tp / (overall_tp + overall_fp) if (overall_tp + overall_fp) > 0 else 0.0
        overall_recall = overall_tp / (overall_tp + overall_fn) if (overall_tp + overall_fn) > 0 else 0.0
        overall_f1 = 2 * (overall_precision * overall_recall) / (overall_precision + overall_recall) if (overall_precision + overall_recall) > 0 else 0.0
        
        metrics['overall'] = {
            'precision': overall_precision,
            'recall': overall_recall,
            'f1': overall_f1,
            'true_positives': overall_tp,
            'false_positives': overall_fp,
            'false_negatives': overall_fn,
            'support': len(true_entities)
        }
        
        return metrics
    
    def find_matches(self, pred_entities: List[Dict], true_entities: List[Dict]) -> Dict:
        """Find matches between predicted and true entities"""
        matches = defaultdict(list)
        used_predictions = set()
        used_truths = set()
        
        # Sort by confidence for predictions
        pred_entities_sorted = sorted(pred_entities, key=lambda x: x.get('confidence', 0), reverse=True)
        
        for pred in pred_entities_sorted:
            if id(pred) in used_predictions:
                continue
                
            best_match = None
            best_score = 0
            
            for true in true_entities:
                if id(true) in used_truths:
                    continue
                
                # Check if labels match
                if pred['label'] != true['label']:
                    continue
                
                # Calculate match score
                score = self.calculate_match_score(pred, true)
                
                if score > best_score and score >= 0.7:  # Threshold for matching
                    best_match = true
                    best_score = score
            
            if best_match:
                matches[pred['label']].append((pred, best_match, best_score))
                used_predictions.add(id(pred))
                used_truths.add(id(best_match))
        
        return matches
    
    def calculate_match_score(self, pred: Dict, true: Dict) -> float:
        """Calculate match score between predicted and true entity"""
        # Text similarity
        text_similarity = self.text_similarity(pred['text'], true['text'])
        
        # Position overlap
        position_overlap = self.calculate_position_overlap(pred, true)
        
        # Combined score
        return 0.6 * text_similarity + 0.4 * position_overlap
    
    def text_similarity(self, text1: str, text2: str) -> float:
        """Calculate text similarity using Jaccard similarity"""
        set1 = set(text1.lower().split())
        set2 = set(text2.lower().split())
        
        intersection = len(set1.intersection(set2))
        union = len(set1.union(set2))
        
        return intersection / union if union > 0 else 0.0
    
    def calculate_position_overlap(self, entity1: Dict, entity2: Dict) -> float:
        """Calculate position overlap between entities"""
        start1, end1 = entity1['start'], entity1['end']
        start2, end2 = entity2['start'], entity2['end']
        
        # Calculate overlap
        overlap_start = max(start1, start2)
        overlap_end = min(end1, end2)
        
        if overlap_start >= overlap_end:
            return 0.0
        
        overlap_length = overlap_end - overlap_start
        length1 = end1 - start1
        length2 = end2 - start2
        
        # IoU (Intersection over Union)
        union_length = length1 + length2 - overlap_length
        return overlap_length / union_length if union_length > 0 else 0.0
    
    def calculate_token_level_metrics(self, predictions: List[List[str]], ground_truth: List[List[str]]) -> Dict:
        """Calculate token-level metrics (BIO tagging)"""
        # Flatten lists
        pred_flat = [token for seq in predictions for token in seq]
        true_flat = [token for seq in ground_truth for token in seq]
        
        # Get unique labels
        labels = list(set(pred_flat + true_flat))
        
        # Calculate metrics
        precision = precision_score(true_flat, pred_flat, average='weighted', zero_division=0)
        recall = recall_score(true_flat, pred_flat, average='weighted', zero_division=0)
        f1 = f1_score(true_flat, pred_flat, average='weighted', zero_division=0)
        
        # Detailed classification report
        report = classification_report(true_flat, pred_flat, labels=labels, zero_division=0, output_dict=True)
        
        return {
            'precision': precision,
            'recall': recall,
            'f1': f1,
            'classification_report': report,
            'labels': labels
        }
    
    def generate_confusion_matrix(self, predictions: List[List[str]], ground_truth: List[List[str]]) -> np.ndarray:
        """Generate confusion matrix for token-level predictions"""
        # Flatten lists
        pred_flat = [token for seq in predictions for token in seq]
        true_flat = [token for seq in ground_truth for token in seq]
        
        # Get unique labels
        labels = sorted(list(set(pred_flat + true_flat)))
        
        # Generate confusion matrix
        cm = confusion_matrix(true_flat, pred_flat, labels=labels)
        
        return cm, labels
    
    def plot_confusion_matrix(self, cm: np.ndarray, labels: List[str], save_path: str = None, *, show: bool = False):
        """Plot confusion matrix"""
        plt.figure(figsize=(12, 10))
        
        # Create heatmap
        sns.heatmap(cm, annot=True, fmt='d', cmap='Blues',
                   xticklabels=labels, yticklabels=labels)
        
        plt.title('NER Confusion Matrix (Token Level)')
        plt.xlabel('Predicted')
        plt.ylabel('True')
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"Confusion matrix saved to {save_path}")
        if show:
            plt.show()
        plt.close()
    
    def analyze_errors(self, predictions: List[Dict], ground_truth: List[Dict]) -> Dict:
        """Analyze prediction errors"""
        pred_entities, true_entities = self.extract_entities_for_comparison(predictions, ground_truth)
        matches = self.find_matches(pred_entities, true_entities)
        
        # Find false positives
        matched_preds = {id(pred) for matches_list in matches.values() for pred, _, _ in matches_list}
        false_positives = [pred for pred in pred_entities if id(pred) not in matched_preds]
        
        # Find false negatives
        matched_trues = {id(true) for matches_list in matches.values() for _, true, _ in matches_list}
        false_negatives = [true for true in true_entities if id(true) not in matched_trues]
        
        # Analyze error types
        error_analysis = {
            'false_positives': {
                'total': len(false_positives),
                'by_type': Counter([fp['label'] for fp in false_positives]),
                'examples': false_positives[:5]  # Top 5 examples
            },
            'false_negatives': {
                'total': len(false_negatives),
                'by_type': Counter([fn['label'] for fn in false_negatives]),
                'examples': false_negatives[:5]  # Top 5 examples
            },
            'low_confidence_correct': [],
            'high_confidence_wrong': []
        }
        
        # Analyze confidence vs accuracy
        for pred, true, score in matches.get('overall', []):
            if score < 0.8:
                error_analysis['low_confidence_correct'].append({
                    'predicted': pred,
                    'true': true,
                    'score': score
                })
        
        return error_analysis
    
    def generate_evaluation_report(self, predictions: List[Dict], ground_truth: List[Dict], 
                                 token_predictions: List[List[str]] = None, 
                                 token_ground_truth: List[List[str]] = None) -> Dict:
        """Generate comprehensive evaluation report"""
        report = {
            'entity_level_metrics': self.calculate_entity_level_metrics(predictions, ground_truth),
            'error_analysis': self.analyze_errors(predictions, ground_truth)
        }
        
        if token_predictions and token_ground_truth:
            report['token_level_metrics'] = self.calculate_token_level_metrics(token_predictions, token_ground_truth)
            cm, labels = self.generate_confusion_matrix(token_predictions, token_ground_truth)
            report['confusion_matrix'] = {
                'matrix': cm.tolist(),
                'labels': labels
            }
        
        return report
    
    def save_metrics(self, metrics: Dict, filepath: str):
        """Save metrics to JSON file"""
        # Convert numpy arrays to lists for JSON serialization
        def convert_numpy(obj):
            if isinstance(obj, np.ndarray):
                return obj.tolist()
            elif isinstance(obj, np.integer):
                return int(obj)
            elif isinstance(obj, np.floating):
                return float(obj)
            return obj
        
        # Convert recursively
        def convert_recursive(obj):
            if isinstance(obj, dict):
                return {k: convert_recursive(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [convert_recursive(item) for item in obj]
            else:
                return convert_numpy(obj)
        
        converted_metrics = convert_recursive(metrics)
        
        with open(filepath, 'w') as f:
            json.dump(converted_metrics, f, indent=2)
        
        print(f"Metrics saved to {filepath}")
    
    def load_metrics(self, filepath: str) -> Dict:
        """Load metrics from JSON file"""
        with open(filepath, 'r') as f:
            return json.load(f)
    
    def compare_models(self, model_metrics: Dict[str, Dict]) -> pd.DataFrame:
        """Compare metrics across multiple models"""
        comparison_data = []
        
        for model_name, metrics in model_metrics.items():
            entity_metrics = metrics.get('entity_level_metrics', {})
            
            for entity_type, metric_values in entity_metrics.items():
                comparison_data.append({
                    'model': model_name,
                    'entity_type': entity_type,
                    'precision': metric_values.get('precision', 0),
                    'recall': metric_values.get('recall', 0),
                    'f1': metric_values.get('f1', 0),
                    'support': metric_values.get('support', 0)
                })
        
        return pd.DataFrame(comparison_data)

# Usage example
if __name__ == "__main__":
    # Example usage
    calculator = NERMetricCalculator()
    
    # Sample predictions and ground truth
    predictions = [
        {'text': 'Amoxicillin', 'label': 'DRUG', 'start': 4, 'end': 15, 'confidence': 0.9},
        {'text': '500mg', 'label': 'STRENGTH', 'start': 16, 'end': 21, 'confidence': 0.95},
        {'text': 'BD', 'label': 'FREQUENCY', 'start': 22, 'end': 24, 'confidence': 0.8}
    ]
    
    ground_truth = [
        {'text': 'Amoxicillin', 'label': 'DRUG', 'start': 4, 'end': 15},
        {'text': '500mg', 'label': 'STRENGTH', 'start': 16, 'end': 21},
        {'text': 'BD', 'label': 'FREQUENCY', 'start': 22, 'end': 24},
        {'text': '7 days', 'label': 'DURATION', 'start': 29, 'end': 35}  # Missed by prediction
    ]
    
    # Calculate metrics
    metrics = calculator.calculate_entity_level_metrics(predictions, ground_truth)
    
    print("Entity-level Metrics:")
    for entity_type, metric_values in metrics.items():
        print(f"{entity_type}:")
        print(f"  Precision: {metric_values['precision']:.3f}")
        print(f"  Recall: {metric_values['recall']:.3f}")
        print(f"  F1: {metric_values['f1']:.3f}")
    
    # Generate full report
    report = calculator.generate_evaluation_report(predictions, ground_truth)
    calculator.save_metrics(report, "ner_evaluation_metrics.json")
