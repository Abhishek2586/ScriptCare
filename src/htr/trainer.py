"""
Training pipeline for TrOCR HTR model
Includes: training loop, validation, checkpointing, learning rate scheduling
"""

import torch
import torch.nn as nn
from torch.utils.data import DataLoader
from transformers import TrOCRProcessor
from pathlib import Path
import json
import time
from typing import Dict, Optional, Tuple
from tqdm import tqdm
import matplotlib.pyplot as plt

from .model import TrOCRModel
from .metrics import compute_cer, compute_wer, MetricsTracker
from .dataset import create_dataloaders


class HTRTrainer:
    """
    Trainer for HTR model with comprehensive monitoring and checkpointing
    
    Args:
        model: TrOCRModel instance
        train_loader: Training dataloader
        val_loader: Validation dataloader
        processor: TrOCR processor
        output_dir: Directory to save checkpoints and logs
        device: Device to train on
        learning_rate: Initial learning rate
        num_epochs: Number of training epochs
        grad_clip: Gradient clipping value
        eval_every: Evaluate every N steps
        save_every: Save checkpoint every N epochs
    """
    
    def __init__(
        self,
        model: TrOCRModel,
        train_loader: DataLoader,
        val_loader: DataLoader,
        processor: TrOCRProcessor,
        output_dir: str = "results/htr",
        device: str = "cuda",
        learning_rate: float = 5e-5,
        num_epochs: int = 50,
        grad_clip: float = 1.0,
        eval_every: int = 100,
        save_every: int = 5
    ):
        self.model = model
        self.train_loader = train_loader
        self.val_loader = val_loader
        self.processor = processor
        self.output_dir = Path(output_dir)
        self.device = device if torch.cuda.is_available() else "cpu"
        self.num_epochs = num_epochs
        self.grad_clip = grad_clip
        self.eval_every = eval_every
        self.save_every = save_every
        
        # Move model to device
        self.model.to(self.device)
        
        # Optimizer
        self.optimizer = torch.optim.AdamW(
            model.parameters(),
            lr=learning_rate,
            weight_decay=0.01
        )
        
        # Learning rate scheduler with warmup
        num_training_steps = len(train_loader) * num_epochs
        num_warmup_steps = int(0.1 * num_training_steps)
        
        from transformers import get_linear_schedule_with_warmup
        self.scheduler = get_linear_schedule_with_warmup(
            self.optimizer,
            num_warmup_steps=num_warmup_steps,
            num_training_steps=num_training_steps
        )
        
        # Metrics tracker
        self.metrics_tracker= MetricsTracker()
        
        # Create output directory
        self.output_dir.mkdir(parents=True, exist_ok=True)
        (self.output_dir / "checkpoints").mkdir(exist_ok=True)
        (self.output_dir / "logs").mkdir(exist_ok=True)
        
        # Training state
        self.global_step = 0
        self.best_val_cer= float('inf')
    
    def train_epoch(self, epoch: int) -> float:
        """Train for one epoch"""
        self.model.train()
        total_loss = 0.0
        num_batches = 0
        
        pbar = tqdm(self.train_loader, desc=f"Epoch {epoch+1}/{self.num_epochs} [Train]")
        
        for batch in pbar:
            pixel_values = batch['pixel_values'].to(self.device)
            labels = batch['labels'].to(self.device)
            
            # Forward pass
            outputs = self.model(pixel_values=pixel_values, labels=labels)
            loss = outputs['loss']
            
            # Backward pass
            self.optimizer.zero_grad()
            loss.backward()
            
            # Gradient clipping
            if self.grad_clip > 0:
                torch.nn.utils.clip_grad_norm_(self.model.parameters(), self.grad_clip)
            
            self.optimizer.step()
            self.scheduler.step()
            
            total_loss += loss.item()
            num_batches += 1
            self.global_step += 1
            
            # Update progress bar
            pbar.set_postfix({'loss': f'{loss.item():.4f}'})
            
            # Evaluation at intervals
            if self.global_step % self.eval_every == 0:
                val_metrics = self.validate()
                self.log_step(epoch, self.global_step, loss.item(), val_metrics)
        
        avg_loss = total_loss / num_batches
        return avg_loss
    
    @torch.no_grad()
    def validate(self) -> Dict[str, float]:
        """Validate on validation set"""
        self.model.eval()
        total_loss = 0.0
        num_batches = 0
        
        all_predictions = []
        all_references = []
        
        pbar = tqdm(self.val_loader, desc="Validating")
        
        for batch in pbar:
            pixel_values = batch['pixel_values'].to(self.device)
            labels = batch['labels'].to(self.device)
            
            # Forward pass
            outputs = self.model(pixel_values=pixel_values, labels=labels)
            loss = outputs['loss']
            
            total_loss += loss.item()
            num_batches += 1
            
            # Generate predictions
            generated_ids = self.model.generate(pixel_values)
            
            # Decode predictions and references
            pred_texts = self.processor.batch_decode(generated_ids, skip_special_tokens=True)
            ref_texts = self.processor.batch_decode(labels, skip_special_tokens=True)
            
            all_predictions.extend(pred_texts)
            all_references.extend(ref_texts)
        
        avg_loss = total_loss / num_batches
        
        # Compute metrics
        cer = compute_cer(all_predictions, all_references)
        wer = compute_wer(all_predictions, all_references)
        
        return {
            'loss': avg_loss,
            'cer': cer,
            'wer': wer
        }
    
    def train(self, resume_from: Optional[str] = None) -> Dict[str, float]:
        """
        Full training loop
        
        Args:
            resume_from: Path to checkpoint to resume from
            
        Returns:
            Best validation metrics
        """
        # Resume from checkpoint if provided
        if resume_from:
            self.load_checkpoint(resume_from)
        
        print(f"Starting training on device: {self.device}")
        print(f"Total epochs: {self.num_epochs}")
        print(f"Train batches: {len(self.train_loader)}")
        print(f"Val batches: {len(self.val_loader)}")
        
        for epoch in range(self.num_epochs):
            # Train
            train_loss = self.train_epoch(epoch)
            
            # Validate
            val_metrics = self.validate()
            
            # Update metrics tracker
            self.metrics_tracker.update(
                epoch=epoch,
                train_cer=train_loss,  # Placeholder, compute actual CER on train if needed
                train_wer=train_loss,
                val_cer=val_metrics['cer'],
                val_wer=val_metrics['wer']
            )
            
            # Log epoch results
            self.log_epoch(epoch, train_loss, val_metrics)
            
            # Save checkpoint if best model
            if val_metrics['cer'] < self.best_val_cer:
                self.best_val_cer = val_metrics['cer']
                self.save_checkpoint(epoch, val_metrics, is_best=True)
                print(f"✓ New best model! Val CER: {val_metrics['cer']:.4f}")
            
            # Regular checkpoint
            if (epoch +1) % self.save_every == 0:
                self.save_checkpoint(epoch, val_metrics)
        
        # Save final metrics
        self.metrics_tracker.save(self.output_dir / "logs" / "metrics_history.json")
        
        # Plot training curves
        self.plot_training_curves()
        
        return self.metrics_tracker.get_best_metrics()
    
    def save_checkpoint(self, epoch: int, metrics: Dict, is_best: bool = False):
        """Save model checkpoint"""
        checkpoint = {
            'epoch': epoch,
            'model_state_dict': self.model.state_dict(),
            'optimizer_state_dict': self.optimizer.state_dict(),
            'scheduler_state_dict': self.scheduler.state_dict(),
            'metrics': metrics,
            'global_step': self.global_step
        }
        
        # Save regular checkpoint
        checkpoint_path = self.output_dir / "checkpoints" / f"checkpoint_epoch_{epoch+1}.pt"
        torch.save(checkpoint, checkpoint_path)
        
        # Save best model
        if is_best:
            best_path = self.output_dir / "checkpoints" / "best_model.pt"
            torch.save(checkpoint, best_path)
            # Also save in pretrained format
            self.model.save_pretrained(self.output_dir / "best_model")
            self.processor.save_pretrained(self.output_dir / "best_model")
    
    def load_checkpoint(self, checkpoint_path: str):
        """Load model from checkpoint"""
        checkpoint = torch.load(checkpoint_path, map_location=self.device)
        
        self.model.load_state_dict(checkpoint['model_state_dict'])
        self.optimizer.load_state_dict(checkpoint['optimizer_state_dict'])
        self.scheduler.load_state_dict(checkpoint['scheduler_state_dict'])
        self.global_step = checkpoint['global_step']
        self.best_val_cer = checkpoint['metrics']['cer']
        
        print(f"Loaded checkpoint from epoch {checkpoint['epoch']}")
    
    def log_step(self, epoch: int, step: int, loss: float, val_metrics: Dict):
        """Log training step"""
        log_entry = {
            'epoch': epoch,
            'step': step,
            'train_loss': loss,
            'val_loss': val_metrics['loss'],
            'val_cer': val_metrics['cer'],
            'val_wer': val_metrics['wer'],
            'timestamp': time.time()
        }
        
        log_file = self.output_dir / "logs" / "training_log.jsonl"
        with open(log_file, 'a') as f:
            f.write(json.dumps(log_entry) + '\n')
    
    def log_epoch(self, epoch: int, train_loss: float, val_metrics: Dict):
        """Log epoch summary"""
        print(f"\n{'='*50}")
        print(f"Epoch {epoch+1}/{self.num_epochs} Summary:")
        print(f"  Train Loss: {train_loss:.4f}")
        print(f"  Val Loss: {val_metrics['loss']:.4f}")
        print(f"  Val CER: {val_metrics['cer']:.4f}")
        print(f"  Val WER: {val_metrics['wer']:.4f}")
        print(f"{'='*50}\n")
    
    def plot_training_curves(self):
        """Plot training and validation curves"""
        history = self.metrics_tracker.history
        
        fig, axes = plt.subplots(1, 2, figsize=(15, 5))
        
        # Loss curves
        axes[0].plot(history['train_cer'], label='Train Loss', marker='o')
        axes[0].plot(history['val_cer'], label='Val Loss', marker='s')
        axes[0].set_xlabel('Epoch')
        axes[0].set_ylabel('Loss')
        axes[0].set_title('Training and Validation Loss')
        axes[0].legend()
        axes[0].grid(True)
        
        # CER/WER curves
        axes[1].plot(history['val_cer'], label='CER', marker='s', color='red')
        axes[1].plot(history['val_wer'], label='WER', marker='^', color='blue')
        axes[1].set_xlabel('Epoch')
        axes[1].set_ylabel('Error Rate')
        axes[1].set_title('Validation CER and WER')
        axes[1].legend()
        axes[1].grid(True)
        
        plt.tight_layout()
        plt.savefig(self.output_dir / "logs" / "training_curves.png", dpi=150)
        plt.close()


def create_trainer(
    train_image_dir: str,
    val_image_dir: str,
    train_annotation: str,
    val_annotation: str,
    model_name: str = "microsoft/trocr-base-handwritten",
    output_dir: str = "results/htr",
    batch_size: int = 8,
    learning_rate: float = 5e-5,
    num_epochs: int = 50,
    max_length: int = 256
) -> HTRTrainer:
    """
    Utility function to create trainer with default settings
    
    Args:
        train_image_dir: Training images directory
        val_image_dir: Validation images directory
        train_annotation: Training annotations file
        val_annotation: Validation annotations file
        model_name: Pretrained model name
        output_dir: Output directory
        batch_size: Batch size
        learning_rate: Learning rate
        num_epochs: Number of epochs
        max_length: Max sequence length
        
    Returns:
        HTRTrainer instance
    """
    # Load processor
    processor = TrOCRProcessor.from_pretrained(model_name)
    
    # Create dataloaders
    train_loader, val_loader = create_dataloaders(
        train_dir=train_image_dir,
        val_dir=val_image_dir,
        train_annotation=train_annotation,
        val_annotation=val_annotation,
        processor=processor,
        batch_size=batch_size,
        max_length=max_length
    )
    
    # Create model
    model = TrOCRModel(model_name=model_name)
    
    # Create trainer
    trainer = HTRTrainer(
        model=model,
        train_loader=train_loader,
        val_loader=val_loader,
        processor=processor,
        output_dir=output_dir,
        learning_rate=learning_rate,
        num_epochs=num_epochs
    )
    
    return trainer
