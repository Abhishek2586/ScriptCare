"""
TrOCR Model wrapper for fine-tuning
"""

import torch
import torch.nn as nn
from transformers import VisionEncoderDecoderModel
from typing import Dict, Optional


class TrOCRModel(nn.Module):
    """
    TrOCR model for handwritten text recognition
    
    Args:
        model_name: HuggingFace model name or path.
            Options:
            - "fathurfrs/trocr-large-handwritten-prescription" (best for prescriptions)
            - "microsoft/trocr-base-handwritten" (general handwriting fallback)
        freeze_encoder: Whether to freeze encoder weights
        label_smoothing: Label smoothing factor
    """
    
    def __init__(
        self,
        model_name: str = "fathurfrs/trocr-large-handwritten-prescription",
        freeze_encoder: bool = False,
        label_smoothing: float = 0.1
    ):
        super(TrOCRModel, self).__init__()
        
        # Load pretrained TrOCR model
        self.model = VisionEncoderDecoderModel.from_pretrained(model_name)
        
        # Freeze encoder if requested
        if freeze_encoder:
            for param in self.model.encoder.parameters():
                param.requires_grad = False
        
        # Set model config
        self.model.config.label_smoothing = label_smoothing
        if hasattr(self.model.config, "max_length"): del self.model.config.max_length
        if hasattr(self.model.config, "num_beams"): del self.model.config.num_beams
        if hasattr(self.model.config, "early_stopping"): del self.model.config.early_stopping
        
        self.model.generation_config.max_length = 256
        self.model.generation_config.num_beams = 4
        self.model.generation_config.early_stopping = True
        
    def forward(
        self,
        pixel_values: torch.Tensor,
        labels: Optional[torch.Tensor] = None,
        **kwargs
    ) -> Dict[str, torch.Tensor]:
        """
        Forward pass
        
        Args:
            pixel_values: Input images [batch_size, channels, height, width]
            labels: Target text tokens [batch_size, seq_length]
            
        Returns:
            Dictionary with loss and logits
        """
        outputs = self.model(
            pixel_values=pixel_values,
            labels=labels,
            **kwargs
        )
        
        return {
            'loss': outputs.loss,
            'logits': outputs.logits
        }
    
    @torch.no_grad()
    def generate(
        self,
        pixel_values: torch.Tensor,
        max_length: int = 256,
        num_beams: int = 4,
        early_stopping: bool = True,
        **kwargs
    ) -> torch.Tensor:
        """
        Generate text from images
        
        Args:
            pixel_values: Input images
            max_length: Maximum sequence length
            num_beams: Beam search beams
            early_stopping: Stop when all beams finish
            
        Returns:
            Generated token IDs
        """
        generated_ids = self.model.generate(
            pixel_values=pixel_values,
            max_length=max_length,
            num_beams=num_beams,
            early_stopping=early_stopping,
            **kwargs
        )
        
        return generated_ids
    
    def get_num_params(self) -> int:
        """Get number of trainable parameters"""
        return sum(p.numel() for p in self.parameters() if p.requires_grad)
    
    def save_pretrained(self, save_directory: str):
        """Save model weights and config"""
        self.model.save_pretrained(save_directory)
    
    @classmethod
    def from_pretrained(cls, model_path: str, **kwargs) -> 'TrOCRModel':
        """Load model from pretrained checkpoint"""
        model = cls(model_name=model_path, **kwargs)
        return model
