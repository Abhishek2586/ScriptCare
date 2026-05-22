"""
Evaluation metrics for HTR: CER (Character Error Rate) and WER (Word Error Rate)
"""

import jiwer
from typing import List, Union, Dict
import Levenshtein


def compute_cer(predictions: Union[str, List[str]], references: Union[str, List[str]]) -> float:
    """
    Compute Character Error Rate (CER)
    
    CER = (S + D + I) / N
    where:
        S = number of substitutions
        D = number of deletions
        I = number of insertions
        N = total number of characters in reference
    
    Args:
        predictions: Predicted text(s)
        references: Reference/gold standard text(s)
        
    Returns:
        CER as a float (0.0 = perfect, 1.0 = all errors)
    """
    if isinstance(predictions, str):
        predictions = [predictions]
    if isinstance(references, str):
        references = [references]
    
    # Ensure lists have same length
    assert len(predictions) == len(references), \
        f"Predictions ({len(predictions)}) and references ({len(references)}) must have same length"
    
    # Compute CER using jiwer
    cer = jiwer.cer(references, predictions)
    
    return cer


def compute_wer(predictions: Union[str, List[str]], references: Union[str, List[str]]) -> float:
    """
    Compute Word Error Rate (WER)
    
    WER = (S + D + I) / N
    where:
        S = number of substitutions
        D = number of deletions
        I = number of insertions
        N = total number of words in reference
    
    Args:
        predictions: Predicted text(s)
        references: Reference/gold standard text(s)
        
    Returns:
        WER as a float (0.0 = perfect, 1.0 = all errors)
    """
    if isinstance(predictions, str):
        predictions = [predictions]
    if isinstance(references, str):
        references = [references]
    
    # Ensure lists have same length
    assert len(predictions) == len(references), \
        f"Predictions ({len(predictions)}) and references ({len(references)}) must have same length"
    
    # Compute WER using jiwer
    wer = jiwer.wer(references, predictions)
    
    return wer


def compute_metrics(
    predictions: List[str],
    references: List[str],
    return_individual: bool = False
) -> Union[float, tuple]:
    """
    Compute both CER and WER metrics
    
    Args:
        predictions: List of predicted texts
        references: List of reference texts
        return_individual: If True, return individual sample metrics
        
    Returns:
        Tuple of (cer, wer) or dict with individual metrics if return_individual=True
    """
    assert len(predictions) == len(references), \
        f"Predictions ({len(predictions)}) and references ({len(references)}) must have same length"
    
    # Overall metrics
    cer= compute_cer(predictions, references)
    wer = compute_wer(predictions, references)
    
    if return_individual:
        individual_cers = []
        individual_wers = []
        
        for pred, ref in zip(predictions, references):
            ind_cer = compute_cer(pred, ref)
            ind_wer= compute_wer(pred, ref)
            individual_cers.append(ind_cer)
            individual_wers.append(ind_wer)
        
        return {
            'overall_cer': cer,
            'overall_wer': wer,
            'individual_cers': individual_cers,
            'individual_wers': individual_wers,
            'mean_cer': sum(individual_cers) / len(individual_cers),
            'mean_wer': sum(individual_wers) / len(individual_wers)
        }
    
    return cer, wer


def compute_edit_distance(prediction: str, reference: str) -> Dict[str, int]:
    """
    Compute detailed edit distance statistics
    
    Args:
        prediction: Predicted text
        reference: Reference text
        
    Returns:
        Dictionary with edit distance breakdown
    """
    # Character-level
    char_ops = Levenshtein.opcodes(reference, prediction)
    
    char_subs = sum(1 for op in char_ops if op[0] == 'replace')
    char_deletes = sum(1 for op in char_ops if op[0] == 'delete')
    char_inserts = sum(1 for op in char_ops if op[0] == 'insert')
    char_correct = sum(1 for op in char_ops if op[0] == 'equal')
    
    # Word-level
    pred_words = prediction.split()
    ref_words = reference.split()
    
    word_ops = Levenshtein.opcodes(ref_words, pred_words)
    
    word_subs = sum(1 for op in word_ops if op[0] == 'replace')
    word_deletes = sum(1 for op in word_ops if op[0] == 'delete')
    word_inserts = sum(1 for op in word_ops if op[0] == 'insert')
    word_correct = sum(1 for op in word_ops if op[0] == 'equal')
    
    return {
        'character_level': {
            'substitutions': char_subs,
            'deletions': char_deletes,
            'insertions': char_inserts,
            'correct': char_correct,
            'total_chars_ref': len(reference)
        },
        'word_level': {
            'substitutions': word_subs,
            'deletions': word_deletes,
            'insertions': word_inserts,
            'correct': word_correct,
            'total_words_ref': len(ref_words)
        }
    }


class MetricsTracker:
    """
    Track metrics across training epochs
    """
    
    def __init__(self):
        self.history = {
            'train_cer': [],
            'train_wer': [],
            'val_cer': [],
            'val_wer': []
        }
        self.best_val_cer = float('inf')
        self.best_val_wer = float('inf')
        self.best_epoch = 0
    
    def update(
        self,
        epoch: int,
        train_cer: float,
        train_wer: float,
        val_cer: float,
        val_wer: float
    ):
        """Update metrics for an epoch"""
        self.history['train_cer'].append(train_cer)
        self.history['train_wer'].append(train_wer)
        self.history['val_cer'].append(val_cer)
        self.history['val_wer'].append(val_wer)
        
        # Track best model
        if val_cer < self.best_val_cer:
            self.best_val_cer = val_cer
            self.best_epoch = epoch
    
    def get_best_metrics(self) -> Dict[str, float]:
        """Get best validation metrics"""
        return {
            'best_val_cer': self.best_val_cer,
            'best_val_wer': self.best_val_wer,
            'best_epoch': self.best_epoch
        }
    
    def save(self, filepath: str):
        """Save metrics history to JSON"""
        import json
        with open(filepath, 'w') as f:
            json.dump({
                'history': self.history,
                'best_metrics': self.get_best_metrics()
            }, f, indent=2)
    
    @classmethod
    def load(cls, filepath: str) -> 'MetricsTracker':
        """Load metrics history from JSON"""
        import json
        with open(filepath, 'r') as f:
            data = json.load(f)
        
        tracker = cls()
        tracker.history = data['history']
        tracker.best_val_cer = data['best_metrics']['best_val_cer']
        tracker.best_val_wer = data['best_metrics']['best_val_wer']
        tracker.best_epoch = data['best_metrics']['best_epoch']
        
        return tracker
