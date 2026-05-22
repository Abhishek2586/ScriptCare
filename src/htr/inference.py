"""
Inference API for HTR model
Handles prediction on cropped text regions and integration with detection output
"""

import torch
from PIL import Image
import numpy as np
from pathlib import Path
from typing import List, Dict, Union, Optional
from transformers import TrOCRProcessor
import cv2

from .model import TrOCRModel


class HTRInference:
    """
    Inference engine for HTR model
    
    Args:
        model_path: Path to trained model directory
        device: Device to run inference on
        beam_size: Beam search size
        confidence_threshold: Minimum confidence threshold
    """
    
    def __init__(
        self,
        model_path: str,
        device: str = "cuda",
        beam_size: int = 4,
        confidence_threshold: float = 0.5
    ):
        self.device = device if torch.cuda.is_available() else "cpu"
        self.beam_size = beam_size
        self.confidence_threshold = confidence_threshold
        
        # Load processor and model
        print(f"Loading HTR model from: {model_path}")
        self.processor = TrOCRProcessor.from_pretrained(model_path)
        self.model = TrOCRModel.from_pretrained(model_path)
        self.model.to(self.device)
        self.model.eval()
        
        print(f"HTR model loaded successfully on {self.device}")
    
    @torch.no_grad()
    def predict_single(
        self,
        image: Union[str, np.ndarray, Image.Image],
        return_confidence: bool = False
    ) -> Union[str, Dict]:
        """
        Predict text from a single image
        
        Args:
            image: Image path, numpy array, or PIL Image
            return_confidence: Whether to return confidence score
            
        Returns:
            Predicted text or dict with text and confidence
        """
        # Load and preprocess image
        if isinstance(image, str):
            image = Image.open(image).convert('RGB')
        elif isinstance(image, np.ndarray):
            image = Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
        
        # Preprocess
        pixel_values = self.processor(images=image, return_tensors='pt').pixel_values
        pixel_values = pixel_values.to(self.device)
        
        # Generate
        generated_ids = self.model.generate(
            pixel_values,
            num_beams=self.beam_size,
            early_stopping=True
        )
        
        # Decode
        predicted_text = self.processor.decode(generated_ids[0], skip_special_tokens=True)
        
        result = {'text': predicted_text}
        
        if return_confidence:
            # Compute confidence (simplified: based on sequence probability)
            outputs = self.model(pixel_values=pixel_values, labels=generated_ids)
            confidence = torch.exp(-outputs['loss']).item()
            result['confidence'] = confidence
        
        return result if return_confidence else predicted_text
    
    @torch.no_grad()
    def predict_batch(
        self,
        images: List[Union[str, np.ndarray, Image.Image]],
        batch_size: int = 8,
        return_confidences: bool = False
    ) -> Union[List[str], List[Dict]]:
        """
        Predict text from batch of images
        
        Args:
            images: List of images
            batch_size: Batch size for inference
            return_confidences: Whether to return confidence scores
            
        Returns:
            List of predicted texts or dicts
        """
        all_results = []
        
        for i in range(0, len(images), batch_size):
            batch_images = images[i:i + batch_size]
            
            # Load and preprocess batch
            batch_pil = []
            for img in batch_images:
                if isinstance(img, str):
                    batch_pil.append(Image.open(img).convert('RGB'))
                elif isinstance(img, np.ndarray):
                    batch_pil.append(Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)))
                else:
                    batch_pil.append(img)
            
            # Process
            inputs = self.processor(images=batch_pil, return_tensors='pt', padding=True)
            pixel_values = inputs.pixel_values.to(self.device)
            
            # Generate
            generated_ids = self.model.generate(
                pixel_values,
                num_beams=self.beam_size,
                early_stopping=True
            )
            
            # Decode
            batch_texts = self.processor.batch_decode(generated_ids, skip_special_tokens=True)
            
            # Build results
            for j, text in enumerate(batch_texts):
                result = {'text': text}
                if return_confidences:
                    # Compute confidence for each sample
                    outputs = self.model(pixel_values=pixel_values[j:j+1], labels=generated_ids[j:j+1])
                    confidence = torch.exp(-outputs['loss']).item()
                    result['confidence'] = confidence
                all_results.append(result)
        
        return all_results if return_confidences else [r['text'] for r in all_results]
    
    def predict_from_detection(
        self,
        image_path: str,
        detection_results: List[Dict],
        return_confidences: bool = False
    ) -> List[Dict]:
        """
        Predict text from detection bounding boxes
        
        Args:
            image_path: Path to original image
            detection_results: List of detection results with 'bbox' keys
            return_confidences: Whether to return confidence scores
            
        Returns:
            List of dicts with bbox, text, and optionally confidence
        """
        # Load image
        image_cv = cv2.imread(image_path)
        image_pil = Image.fromarray(cv2.cvtColor(image_cv, cv2.COLOR_BGR2RGB))
        
        # Extract crops
        crops = []
        valid_indices = []
        
        for i, det in enumerate(detection_results):
            bbox = det.get('bbox', None)
            if bbox is None:
                continue
            
            x1, y1, x2, y2 = map(int, bbox)
            crop = image_pil.crop((x1, y1, x2, y2))
            crops.append(crop)
            valid_indices.append(i)
        
        # Batch predict
        predictions = self.predict_batch(crops, return_confidences=return_confidences)
        
        # Combine with detection info
        results = []
        for i, idx in enumerate(valid_indices):
            result = {
                'index': idx,
                'bbox': detection_results[idx]['bbox'],
                'class': detection_results[idx].get('class', None),
                'text': predictions[i] if isinstance(predictions, list) else predictions[i]['text']
            }
            if return_confidences and isinstance(predictions[0], dict):
                result['confidence'] = predictions[i]['confidence']
            results.append(result)
        
        return results
    
    def set_beam_size(self, beam_size: int):
        """Set beam search size"""
        self.beam_size = beam_size
    
    def set_confidence_threshold(self, threshold: float):
        """Set confidence threshold"""
        self.confidence_threshold = threshold


def create_inference_engine(
    model_path: str,
    device: str = "auto",
    **kwargs
) -> HTRInference:
    """
    Factory function to create inference engine
    
    Args:
        model_path: Path to model
        device: Device (auto/cuda/cpu)
        **kwargs: Additional arguments for HTRInference
        
    Returns:
        HTRInference instance
    """
    if device == "auto":
        device = "cuda" if torch.cuda.is_available() else "cpu"
    
    return HTRInference(model_path=model_path, device=device, **kwargs)
