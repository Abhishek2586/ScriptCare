"""
synthetic_generator.py  –  ScriptCare
Generates synthetic prescription images using drug names from DrugBank + FDA databases.
Saves images + COCO-format annotations.

Run from: d:\\SCare\\ScriptCare\\
"""

import json
import random
import string
import warnings
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

warnings.filterwarnings("ignore")

# ── Paths ─────────────────────────────────────────────────────────────────────
ROOT         = Path(r"d:\SCare\ScriptCare")
DRUG_DB_JSON = ROOT / "data/raw/drug_names_all.json"
DRUG_DB_TOP  = ROOT / "data/raw/drug_names_top500.json"
FONTS_DIR    = ROOT / "fonts"
OUT_IMAGES   = ROOT / "data/synthetic/images"
OUT_ANNOT    = ROOT / "data/synthetic/annotations.json"
OUT_IMAGES.mkdir(parents=True, exist_ok=True)

# ── Drug content pools ────────────────────────────────────────────────────────
DOSAGES    = ["5mg", "10mg", "20mg", "25mg", "50mg", "100mg", "250mg",
              "500mg", "1g", "5ml", "10ml", "15ml", "1 tablet", "2 tablets"]
FREQUENCIES = ["OD", "BD", "TDS", "QID", "PRN", "SOS", "once daily",
                "twice daily", "three times a day", "four times a day"]
DURATIONS  = ["3 days", "5 days", "7 days", "10 days", "14 days",
              "1 week", "2 weeks", "1 month", "as needed"]
ROUTES     = ["", "PO", "IV", "IM", "topical", "SL"]
INSTRUCTIONS = ["after meals", "before meals", "with food", "on empty stomach",
                "before sleep", "with warm water", "with milk"]
DRUG_TYPES  = ["Tab", "Cap", "Syp", "Inj", "Oint", "Drops", "Susp"]

DOCTOR_TITLES  = ["Dr.", "Prof. Dr.", "Dr. (Prof)"]
QUALIFICATIONS = ["MBBS", "MBBS MD", "MBBS MS", "MBBS FRCP", "BDS MDS"]
SPECIALTIES    = ["General Physician", "Cardiologist", "Dermatologist",
                  "Pediatrician", "Neurologist", "Orthopedic Surgeon"]

BG_COLORS  = [(255, 255, 250), (255, 252, 240), (248, 248, 255), (255, 255, 255)]
INK_COLORS = [(0, 0, 0), (10, 10, 80), (20, 0, 100), (0, 30, 100)]


def load_drug_names() -> list[str]:
    for path in [DRUG_DB_TOP, DRUG_DB_JSON]:
        if path.exists():
            with open(path, "r") as f:
                names = json.load(f)
            print(f"Loaded {len(names)} drug names from {path.name}")
            return names
    # Fallback built-in list
    print("[WARN] No drug DB found; using built-in fallback list.")
    return ["Amoxicillin", "Paracetamol", "Ibuprofen", "Metformin", "Atenolol",
            "Aspirin", "Cetirizine", "Omeprazole", "Metronidazole", "Ciprofloxacin",
            "Azithromycin", "Lisinopril", "Amlodipine", "Atorvastatin", "Pantoprazole"]


def load_fonts(font_size: int = 22) -> list:
    """Load all .ttf fonts from fonts/ directory; fallback to PIL default."""
    fonts = []
    for ttf in FONTS_DIR.glob("*.ttf"):
        try:
            fonts.append(ImageFont.truetype(str(ttf), font_size))
        except Exception:
            pass
    if not fonts:
        fonts = [ImageFont.load_default()]
        print("[WARN] No .ttf fonts found in fonts/. Using PIL default.")
    return fonts


def random_name() -> str:
    first = random.choice(["Arjun", "Priya", "Mohammed", "Sarah", "Raj",
                            "Anita", "David", "Fatima", "John", "Mina",
                            "Hasan", "Meera", "Ahmed", "Lena", "Rohan"])
    last  = random.choice(["Sharma", "Patel", "Khan", "Smith", "Jones",
                            "Rahman", "Singh", "Ali", "Kumar", "Nair",
                            "Chowdhury", "Das", "Bose", "Roy", "Gupta"])
    return f"{first} {last}"


def generate_rx_line(drug_names: list[str]) -> str:
    """Generate one medication line like: Tab Amoxicillin 500mg BD x 7 days PC"""
    drug  = random.choice(drug_names)
    dtype = random.choice(DRUG_TYPES)
    dose  = random.choice(DOSAGES)
    freq  = random.choice(FREQUENCIES)
    dur   = random.choice(DURATIONS)
    instr = random.choice(INSTRUCTIONS) if random.random() < 0.6 else ""
    parts = [f"{dtype} {drug}", dose, freq, f"x {dur}"]
    if instr:
        parts.append(instr)
    return "  ".join(parts)


def add_noise_texture(img_array: np.ndarray, sigma: float = 3.0) -> np.ndarray:
    noise = np.random.normal(0, sigma, img_array.shape).astype(np.int16)
    return np.clip(img_array.astype(np.int16) + noise, 0, 255).astype(np.uint8)


def apply_degradations(pil_img: Image.Image) -> Image.Image:
    """Apply random realistic degradations to a PIL image."""
    img = np.array(pil_img)

    # Rotation
    if random.random() < 0.7:
        angle = random.uniform(-5, 5)
        h, w  = img.shape[:2]
        M = cv2.getRotationMatrix2D((w // 2, h // 2), angle, 1.0)
        img = cv2.warpAffine(img, M, (w, h), borderValue=(255, 255, 255))

    # Gaussian blur
    if random.random() < 0.2:
        k = random.choice([3, 5])
        img = cv2.GaussianBlur(img, (k, k), 0)

    # Gaussian noise
    if random.random() < 0.3:
        img = add_noise_texture(img, sigma=random.uniform(2, 8))

    # Brightness
    if random.random() < 0.5:
        factor = random.uniform(0.8, 1.2)
        img = np.clip(img.astype(np.float32) * factor, 0, 255).astype(np.uint8)

    # Perspective
    if random.random() < 0.15:
        h, w = img.shape[:2]
        d = 20
        src = np.float32([[0, 0], [w, 0], [0, h], [w, h]])
        dst = np.float32([
            [random.randint(0, d), random.randint(0, d)],
            [w - random.randint(0, d), random.randint(0, d)],
            [random.randint(0, d), h - random.randint(0, d)],
            [w - random.randint(0, d), h - random.randint(0, d)],
        ])
        M = cv2.getPerspectiveTransform(src, dst)
        img = cv2.warpPerspective(img, M, (w, h), borderValue=(255, 255, 255))

    # JPEG compression
    if random.random() < 0.3:
        quality = random.randint(70, 95)
        _, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, quality])
        img = cv2.imdecode(buf, cv2.IMREAD_COLOR)

    return Image.fromarray(img)


def generate_prescription(drug_names: list[str], fonts: list, width=794, height=1123) -> tuple:
    """
    Generate one synthetic prescription image with COCO annotations.
    Returns (pil_image, list_of_annotation_dicts, prescription_text_dict)
    """
    bg_color  = random.choice(BG_COLORS)
    ink_color = random.choice(INK_COLORS)
    img  = Image.new("RGB", (width, height), bg_color)
    draw = ImageDraw.Draw(img)

    font_lg = random.choice(fonts)
    font_sm = font_lg  # same font, size handled at load

    annotations = []
    cat_map = {"header": 1, "doctor_info": 2, "drug_line": 3,
               "signature": 6, "instructions": 7}

    def draw_text_with_bbox(text: str, x: int, y: int,
                            category: str, font) -> int:
        """Draw text, record bbox, return new y position."""
        # Add slight hand-jitter
        jx = x + random.randint(-3, 3)
        jy = y + random.randint(-2, 2)
        draw.text((jx, jy), text, fill=ink_color, font=font)
        bbox_w, bbox_h = draw.textlength(text, font=font), 24
        annotations.append({
            "category": category,
            "bbox"    : [jx, jy, int(bbox_w), bbox_h],
            "text"    : text,
        })
        return y + bbox_h + random.randint(2, 6)

    y = 30
    # ── Header ──────────────────────────────────────────────────
    clinic_name = f"{random.choice(['City', 'Central', 'Metro', 'Care', 'Health'])} " \
                  f"{random.choice(['Clinic', 'Medical Centre', 'Hospital', 'Healthcare'])}"
    y = draw_text_with_bbox(clinic_name.upper(), 60, y, "header", font_lg) + 5

    # ── Doctor info ──────────────────────────────────────────────
    doc_name = f"{random.choice(DOCTOR_TITLES)} {random_name()}"
    qual     = random.choice(QUALIFICATIONS)
    spec     = random.choice(SPECIALTIES)
    reg      = "".join(random.choices(string.digits, k=6))
    y = draw_text_with_bbox(f"{doc_name}, {qual}", 60, y, "doctor_info", font_sm)
    y = draw_text_with_bbox(f"{spec}  |  Reg. No: {reg}", 60, y, "doctor_info", font_sm) + 10

    # Separator
    draw.line([(40, y), (width - 40, y)], fill=ink_color, width=1)
    y += 15

    # Rx symbol
    draw.text((60, y), "Rx", fill=ink_color, font=font_lg)
    y += 30

    # ── Drug lines ────────────────────────────────────────────────
    num_drugs = random.randint(1, 5)
    for i in range(num_drugs):
        line = generate_rx_line(drug_names)
        y = draw_text_with_bbox(f"{i+1}. {line}", 80, y, "drug_line", font_sm) + 5

    y += 30
    # ── Instructions ──────────────────────────────────────────────
    if random.random() < 0.6:
        instr = random.choice(["Take after food.", "Drink plenty of water.",
                                "Avoid alcohol.", "Rest well.",
                                "Follow up after 1 week.", "Return if symptoms persist."])
        y = draw_text_with_bbox(f"Note: {instr}", 60, y, "instructions", font_sm) + 20

    # ── Signature ─────────────────────────────────────────────────
    sig_y = max(y, height - 150)
    draw.text((60, sig_y), "Date: ___________", fill=ink_color, font=font_sm)
    sig_text = f"Signature: {'~' * random.randint(8, 15)}"
    draw_text_with_bbox(sig_text, 400, sig_y, "signature", font_sm)

    return img, annotations


def build_coco(all_images: list[dict], all_annots: list[dict]) -> dict:
    return {
        "info"       : {"description": "ScriptCare Synthetic Prescription Dataset", "version": "1.0"},
        "images"     : all_images,
        "annotations": all_annots,
        "categories" : [
            {"id": 1, "name": "header"},
            {"id": 2, "name": "doctor_info"},
            {"id": 3, "name": "drug_line"},
            {"id": 4, "name": "dosage_line"},
            {"id": 5, "name": "duration_line"},
            {"id": 6, "name": "signature"},
            {"id": 7, "name": "instructions"},
        ],
    }


def main(n_images: int = 5000):
    print("=" * 55)
    print(f"Synthetic Prescription Generator – {n_images} images")
    print("=" * 55)

    drug_names = load_drug_names()
    fonts      = load_fonts(font_size=22)

    coco_images = []
    coco_annots = []
    annot_id    = 1

    for idx in range(1, n_images + 1):
        try:
            pil_img, raw_annots = generate_prescription(drug_names, fonts)
            pil_img = apply_degradations(pil_img)

            fname = f"synthetic_{idx:05d}.jpg"
            save_path = OUT_IMAGES / fname
            pil_img.save(str(save_path), "JPEG", quality=90)

            w, h = pil_img.size
            img_id = idx
            coco_images.append({"id": img_id, "file_name": fname,
                                 "width": w, "height": h})

            cat_map = {"header": 1, "doctor_info": 2, "drug_line": 3,
                       "dosage_line": 4, "duration_line": 5,
                       "signature": 6, "instructions": 7}

            for ann in raw_annots:
                bx, by, bw, bh = ann["bbox"]
                coco_annots.append({
                    "id"         : annot_id,
                    "image_id"   : img_id,
                    "category_id": cat_map.get(ann["category"], 3),
                    "bbox"       : [bx, by, bw, bh],
                    "area"       : bw * bh,
                    "text"       : ann["text"],
                    "iscrowd"    : 0,
                })
                annot_id += 1

        except Exception as e:
            print(f"[WARN] Failed image {idx}: {e}")
            continue

        if idx % 500 == 0:
            print(f"  Generated {idx}/{n_images} …")

    coco = build_coco(coco_images, coco_annots)
    with open(OUT_ANNOT, "w") as f:
        json.dump(coco, f, indent=2)

    print(f"\n── Done ──")
    print(f"  Images     : {len(coco_images)}")
    print(f"  Annotations: {len(coco_annots)}")
    print(f"  Saved to   : {OUT_IMAGES}")
    print(f"  COCO JSON  : {OUT_ANNOT}")


if __name__ == "__main__":
    import sys
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 5000
    main(n)
