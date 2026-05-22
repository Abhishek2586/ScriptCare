"""
HTR Module for Handwritten Text Recognition
"""

from .dataset import HTRDataset, collate_fn
from .model import TrOCRModel
from .metrics import compute_cer, compute_wer
from .inference import HTRInference

__all__ = [
    'HTRDataset',
    'collate_fn',
    'TrOCRModel',
    'compute_cer',
    'compute_wer',
    'HTRInference'
]
