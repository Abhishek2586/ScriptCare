"""
ScriptCare NER Module
Named Entity Recognition for Medical Prescription Analysis
"""

try:
    # Model-based NER (torch/transformers required). Keep optional so the
    # rule-based pipeline can run without heavy ML dependencies installed.
    from .model import BioClinicalBERTNER, BiLSTMCRFNER  # type: ignore
except Exception:  # pragma: no cover
    BioClinicalBERTNER = None  # type: ignore
    BiLSTMCRFNER = None  # type: ignore
from .rule_based import RuleBasedExtractor
from .validation import DrugValidator, SpellingCorrector
from .confidence import ConfidenceScorer
from .pipeline import NERPipeline
from .abbreviation import AbbreviationExpander

try:
    from .dataset import NERDataset  # type: ignore
except Exception:  # pragma: no cover
    NERDataset = None  # type: ignore

try:
    from .metrics import NERMetricCalculator  # type: ignore
except Exception:  # pragma: no cover
    NERMetricCalculator = None  # type: ignore

__all__ = [
    # Model-based NER (torch/transformers required) is optional at import time.
    # If torch isn't installed, these names may not exist.
    'BioClinicalBERTNER',
    'BiLSTMCRFNER',
    'RuleBasedExtractor',
    'DrugValidator',
    'SpellingCorrector',
    'ConfidenceScorer',
    'NERPipeline',
    'NERDataset',
    'NERMetricCalculator',
    'AbbreviationExpander'
]

__version__ = '1.0.0'
