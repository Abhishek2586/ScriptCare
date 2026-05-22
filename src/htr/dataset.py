"""
Dataset class for HTR training and evaluation
Handles cropped text regions from medical prescriptions
"""

import torch
from torch.utils.data import Dataset, DataLoader
from PIL import Image
import os
import json
import numpy as np
from pathlib import Path
from typing import List, Dict, Tuple, Optional
import albumentations as A
from albumentations.pytorch import ToTensorV2


class HTRDataset(Dataset):
    """
    Dataset for Handwritten Text Recognition using TrOCR
    
    Args:
        image_dir: Directory containing cropped text region images
        annotation_file: JSON file with annotations (format: {"images": [{"filename": "...", "text": "..."}]})
        processor: TrOCR processor for tokenization
        max_length: Maximum sequence length for tokenization
        transform: Albumentations transforms for data augmentation
    """
    
    def __init__(
        self,
        image_dir: str,
        annotation_file: str,
        processor=None,
        max_length: int = 256,
        transform: Optional[A.Compose] = None
    ):
        self.image_dir = Path(image_dir)
        self.max_length = max_length
        self.transform = transform
        
        # Load annotations
        with open(annotation_file, 'r', encoding='utf-8') as f:
            annotations = json.load(f)
        
        self.images = []
        self.texts = []
        
        for item in annotations.get('images', []):
            if 'filename' in item and 'text' in item:
                self.images.append(item['filename'])
                self.texts.append(item['text'])
        
        self.processor = processor
        
        # Default transforms for training (if none provided)
        if transform is None and processor is not None:
            self.transform = A.Compose([
                A.Resize(height=224, width=224),
                A.Normalize(mean=(0.5,), std=(0.5,)),
                ToTensorV2()
            ])
    
    def __len__(self) -> int:
        return len(self.images)
    
    def __getitem__(self, idx: int) -> Dict[str, torch.Tensor]:
        img_name = self.images[idx]
        text = self.texts[idx]
        
        # Load image
        img_path = self.image_dir / img_name
        image = Image.open(img_path).convert('RGB')
        image_np = np.array(image)
        
        # Apply transforms
        if self.transform:
            transformed = self.transform(image=image_np)
            pixel_values = transformed['image']
        else:
            # Use processor if available
            if self.processor:
                encoded = self.processor(
                    images=image,
                    text=text,
                    padding='max_length',
                    max_length=self.max_length,
                    truncation=True,
                    return_tensors='pt'
                )
                return {
                    'pixel_values': encoded['pixel_values'].squeeze(0),
                    'labels': encoded['labels'].squeeze(0)
                }
            else:
                # Basic conversion to tensor
                pixel_values = torch.from_numpy(image_np).permute(2, 0, 1).float() / 255.0
        
        # Tokenize text if processor exists
        if self.processor:
            labels = self.processor.tokenizer.encode(
                text,
                padding='max_length',
                max_length=self.max_length,
                truncation=True,
                return_tensors='pt'
            ).squeeze(0)
        else:
            # Fallback: create dummy labels
            labels = torch.zeros(self.max_length, dtype=torch.long)
        
        return {
            'pixel_values': pixel_values,
            'labels': labels
        }


def collate_fn(batch: List[Dict[str, torch.Tensor]]) -> Dict[str, torch.Tensor]:
    """
    Custom collate function for batching
    
    Args:
        batch: List of dataset items
        
    Returns:
        Batched tensors
    """
    pixel_values = torch.stack([item['pixel_values'] for item in batch])
    labels = torch.stack([item['labels'] for item in batch])
    
    return {
        'pixel_values': pixel_values,
        'labels': labels
    }


def create_dataloaders(
    train_dir: str,
    val_dir: str,
    train_annotation: str,
    val_annotation: str,
    processor=None,
    batch_size: int = 8,
    max_length: int = 256,
    num_workers: int = 4
) -> Tuple[DataLoader, DataLoader]:
    """
    Create train and validation dataloaders
    
    Args:
        train_dir: Training images directory
        val_dir: Validation images directory
        train_annotation: Training annotations file
        val_annotation: Validation annotations file
        processor: TrOCR processor
        batch_size: Batch size
        max_length: Max sequence length
        num_workers: Number of data loading workers
        
    Returns:
        train_loader, val_loader
    """
    # Training transforms with augmentation
    train_transform = A.Compose([
        A.RandomResizedCrop(height=224, width=224, scale=(0.9, 1.0)),
        A.Rotate(limit=10),
        A.GaussNoise(var_limit=(10.0, 50.0)),
        A.RandomBrightnessContrast(brightness_limit=0.1, contrast_limit=0.1),
        A.Normalize(mean=(0.5,), std=(0.5,)),
        ToTensorV2()
    ])
    
    # Validation transforms (no augmentation)
    val_transform = A.Compose([
        A.Resize(height=224, width=224),
        A.Normalize(mean=(0.5,), std=(0.5,)),
        ToTensorV2()
    ])
    
    train_dataset = HTRDataset(
        image_dir=train_dir,
        annotation_file=train_annotation,
        processor=processor,
        max_length=max_length,
        transform=train_transform
    )
    
    val_dataset = HTRDataset(
        image_dir=val_dir,
        annotation_file=val_annotation,
        processor=processor,
        max_length=max_length,
        transform=val_transform
    )
    
    train_loader= DataLoader(
        train_dataset,
        batch_size=batch_size,
        shuffle=True,
        num_workers=num_workers,
        collate_fn=collate_fn,
        pin_memory=True
    )
    
    val_loader = DataLoader(
        val_dataset,
        batch_size=batch_size,
        shuffle=False,
        num_workers=num_workers,
        collate_fn=collate_fn,
        pin_memory=True
    )
    
    return train_loader, val_loader
