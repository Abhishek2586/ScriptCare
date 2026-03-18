import pandas as pd
import matplotlib.pyplot as plt
import os

csv_path = os.path.join('runs', 'detect', 'train8', 'results.csv')
if not os.path.exists(csv_path):
    raise FileNotFoundError(csv_path)

df = pd.read_csv(csv_path)

fig, axs = plt.subplots(2, 2, figsize=(10, 8))

# losses
axs[0,0].plot(df['epoch'], df['train/box_loss'], label='train/box')
axs[0,0].plot(df['epoch'], df['train/cls_loss'], label='train/cls')
axs[0,0].plot(df['epoch'], df['train/dfl_loss'], label='train/dfl')
axs[0,0].set_title('Training losses')
axs[0,0].legend()

# precision & recall
axs[0,1].plot(df['epoch'], df['metrics/precision(B)'], label='precision')
axs[0,1].plot(df['epoch'], df['metrics/recall(B)'], label='recall')
axs[0,1].set_title('Precision & Recall')
axs[0,1].legend()

# mAP
axs[1,0].plot(df['epoch'], df['metrics/mAP50(B)'], label='mAP50')
axs[1,0].plot(df['epoch'], df['metrics/mAP50-95(B)'], label='mAP50-95')
axs[1,0].set_title('mAP')
axs[1,0].legend()

# validation loss
axs[1,1].plot(df['epoch'], df['val/box_loss'], label='val/box')
axs[1,1].plot(df['epoch'], df['val/cls_loss'], label='val/cls')
axs[1,1].plot(df['epoch'], df['val/dfl_loss'], label='val/dfl')
axs[1,1].set_title('Validation losses')
axs[1,1].legend()

plt.tight_layout()
out_path = os.path.join('runs', 'detect', 'train8', 'training_plots.png')
plt.savefig(out_path)
print('Saved plot to', out_path)
plt.close()
