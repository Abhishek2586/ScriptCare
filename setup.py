import os

base_dir = r"d:\SCare\ScriptCare"
dirs = [
    "data/raw/iam",
    "data/raw/rimes",
    "data/raw/cvl",
    "data/raw/kaggle_medical",
    "data/raw/real_prescriptions/clinic_batch1",
    "data/raw/real_prescriptions/clinic_batch2",
    "data/raw/real_prescriptions/crowdsourced",
    "data/raw/rxnorm",
    "data/raw/drugbank",
    "data/synthetic",
    "data/annotations/label_studio_exports",
    "data/preprocessed",
    "data/train/images",
    "data/train/annotations",
    "data/val/images",
    "data/val/annotations",
    "data/test/images",
    "data/test/annotations",
    "src/preprocessing",
    "src/utils",
    "src/data_analysis",
    "models",
    "results/preprocessing_examples",
    "results/dataset_statistics",
    "docs/dataset",
    "notebooks",
    "scripts",
    "configs",
    "fonts"
]

os.makedirs(base_dir, exist_ok=True)
for d in dirs:
    path = os.path.join(base_dir, d)
    os.makedirs(path, exist_ok=True)
    with open(os.path.join(path, ".gitkeep"), "w") as f:
        pass

readme = """# ScriptCare Project

This is the Dataset & Preprocessing structure for the ScriptCare project.

## Directories
- `data/`: Raw, synthetic, and preprocessed datasets.
- `src/`: Python source code modules.
- `models/`: Models and weights.
- `results/`: Processed outputs and statistics.
- `docs/`: Project documentation.
- `notebooks/`: Jupyter notebooks.
- `scripts/`: Helper scripts.
- `configs/`: Configuration files.
- `fonts/`: Fonts for synthetic dataset generation.
"""
with open(os.path.join(base_dir, "README.md"), "w") as f:
    f.write(readme)

gitignore = """# Large data files
*.jpg
*.jpeg
*.png
*.pt
*.pth

# Ignore everything in data folder
data/*
# Except the folder structure
!data/**/
!data/**/.gitkeep
"""
with open(os.path.join(base_dir, ".gitignore"), "w") as f:
    f.write(gitignore)

print("Created directory structure, README.md, and .gitignore successfully.")
