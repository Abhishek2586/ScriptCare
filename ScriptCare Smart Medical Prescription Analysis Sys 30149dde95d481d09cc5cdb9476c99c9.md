# ScriptCare: Smart Medical Prescription Analysis System - Project Workflow Plan

**Version:** 1.0  

**Status:** Approved for Execution  

**Target:** Submission-Ready, Patent-Friendly, Research-Grade Final Project

---

# 1. Full Project Architecture Flow (High-Level)

## System Pipeline

The system follows a sequential pipeline approach to ensure modularity and debuggability.

```mermaid
graph TD
    A[Input Image] --> B[Preprocessing Module]
    B --> C[Text Region Detection]
    C --> D[Handwriting Recognition HTR]
    D --> E[Medical Entity Extraction NLP]
    E --> F[Validation & Correction Layer]
    F --> G[Structured JSON Output]
    G --> H[Frontend UI / EMR Integration]

    subgraph "Preprocessing"
    B1[Denoising] --> B2[Skew Correction]
    B2 --> B3[Adaptive Thresholding]
    end

    subgraph "Detection (YOLO/R-CNN)"
    C1[Doctor Details]
    C2[Patient Details]
    C3[Drug List Area]
    C4[Signature]
    end

    subgraph "Validation (Databases)"
    F1[RxNorm/DrugBank Lookup] --> F2[Fuzzy Matching]
    F2 --> F3[Confidence Scoring]
    end
```

## Data Flow

1. **Input:** User uploads an image via React Frontend.
2. **API:** FastAPI backend receives binary image.
3. **Preprocessing:** OpenCV cleans the image (removes shadows, corrects skew).
4. **Detection:** YOLOv8/Faster R-CNN identifies blocks (Header, Drug Lines, Footer).
5. **Access:** Each cropped drug line is passed to the HTR Model.
6. **Recognition:** TrOCR/CRNN converts image processing chips to raw text.
7. **Extraction:** BERT/BiLSTM-CRF extracts entities (Name, Dosage, Frequency).
8. **Validation:** Extracted terms are matched against medical dictionaries (RxNorm) to correct spelling.
9. **Output:** JSON response sent back to Frontend.

---

# 2. Dataset & Data Collection Plan

## A. Publicly Available Datasets (Benchmarks)

You must use a mix of general handwriting datasets (for pre-training) and medical-specific ones (for fine-tuning).

1. **IAM Handwriting Database:** The gold standard for English handwriting.
    - *Role:* Pre-training the HTR model.
    - *Link:* [FKI Research Group](https://fki.tic.heia-fr.ch/databases/download-the-iam-handwriting-database)
2. **RIMES Dataset:** (French but excellent for structure) Good for line segmentation pre-training.
    - *Role:* Segmentation and structure learning.
    - *Link:* [RIMES Database](http://www.a2ialab.com/doku.php?id=rimes_database:start)
3. **Kaggle: Handwritten Medical Prescriptions Collection:** Real medical scripts.
    - *Role:* Fine-tuning and specific medical validation.
    - *Link:* [Kaggle Medical Prescriptions](https://www.kaggle.com/datasets)
4. **Doctors' Prescriptions Handwriting Dataset (Roboflow):** Annotated samples for object detection.
    - *Role:* Training the Text Region Detection model.
    - *Link:* [Roboflow Universe](https://universe.roboflow.com/)
5. **Doctor's Handwritten Prescription BD Dataset:**
    - *Role:* Diversity in handwriting styles.
    - *Link:* [Kaggle BD Dataset](https://www.kaggle.com/datasets)
6. **CVL Database:**
    - *Role:* Baseline comparison for HTR performance.
    - *Link:* [CVL Database](https://cvl.tuwien.ac.at/research/cvl-databases/an-off-line-database-for-writer-retrieval-writer-identification-and-word-spotting/)

## B. Synthetic Dataset Creation (Crucial for Volume)

Since real prescription data is scarce, you **must** generate synthetic data.

- **Tools:** `TextRecognitionDataGenerator` (TRDG) or `ScrabbleGAN`.
- **Strategy:**
    - Create a list of 10,000 drug names (from DrugBank).
    - Create a list of common medical abbreviations (OD, BD, TID, SOS).
    - Use "handwriting" fonts (Google Fonts: *Dancing Script*, *Pacifico*, *Caveat*) or GAN-generated strokes.
    - Apply distortions: Gaussian noise, elastic transform, blur.

## C. Dataset Splits

- **Train:** 70% (Heavy mix of synthetic + real)
- **Validation:** 15% (Real images only - to ensure model generalizes to reality)
- **Test:** 15% (Real images only - never seen by model)

## D. Annotation Format

- **Detection:** YOLO format (`class x_center y_center width height`).
    - Classes: `header`, `drug_line`, `frequency`, `duration`, `signature`.
- **Recognition:** Text files corresponding to image crops.

## E. Ethical Data Collection

- **Guidelines:** If collecting real prescriptions from local doctors/clinics:
    - **Anonymization:** Physically blackout Patient Name, Age, and Doctor ID before scanning.
    - **Consent:** Signed consent form from the clinic head.
    - **Privacy:** Data used strictly for research, stored offline or on secure servers only.

---

# 3. Module-Wise Implementation Plan

## A. Image Preprocessing

**Goal:** Enhance image quality for better OCR.

- **Denoising:** Non-local Means Denoising (`cv2.fastNlMeansDenoising`) to remove paper grain.
- **Binarization:** Adaptive Gaussian Thresholding (handles shadows better than global thresholding).
- **Skew Correction:** Projection Profile method or Hough Line Transform to rotate image to 0 degrees.
- **Normalization:** Rescale all images to fixed DPI (text height normalization).
- **Augmentation (Training):** Random rotation (+/- 5 deg), salt-and-pepper noise, brightness variation.

## B. Text Region Detection

**Goal:** Isolate the area containing the drug info.

- **Model Selection:** **YOLOv8** (best trade-off for speed/accuracy) or **Faster R-CNN** (higher accuracy, slower).
    - *Recommendation:* **YOLOv8-Nano** or **Small** for speed/mobile-readiness.
- **Classes:**
    1. `Rx_Symbol` (Start of script)
    2. `Drug_Name`
    3. `Dosage_Instruction` (e.g., "500mg twice daily")
    4. `Doctor_Signature` (Validation)

## C. Handwriting Recognition Model (The Core)

**Goal:** Convert image chips to text.

- **Architecture Choice:** **TrOCR (Transformer OCR)** by Microsoft.
    - *Why?* SOTA performance, surpasses CNN-RNN-CTC methods. Pre-trained on huge printed/handwritten datasets.
- **Alternative:** **CRNN + CTC** (simpler, faster, easier to explain in basic conceptual papers).
- **Fine-Tuning Strategy:**
    - Start with `microsoft/trocr-base-handwritten`.
    - Freeze early layers, fine-tune last 2 layers on your Medical/Synthetic dataset.
    - **Hyperparameters:** Learning rate `5e-5`, Batch size `16`, 20-30 epochs.

## D. Medical Information Extraction (NLP)

**Goal:** Turn raw text string "Paracetamol 500mg 1-0-1 5 days" into structured JSON.

- **Approach:** **Hybrid Rule-Based + NER.**
- **NER Model:** Fine-tune `ClinicalBERT` or `BioBERT`.
    - *Entities:* `DRUG`, `STRENGTH` (500mg), `FREQUENCY` (BD, 1-0-1), `DURATION` (5 days), `ROUTE` (oral).
- **Regex Fallback:** For structured patterns like "1-0-1" or "2 tab", simple Regex is faster and often more accurate than deep learning.

## E. Validation & Correction Layer

**Goal:** Fix "Paracitamol" -> "Paracetamol".

- **Dictionary:** Load a clean CSV from **RxNorm** or **OpenFDA** containing valid drug names.
- **Algorithm:**
    - Compute **Levenshtein Distance** between extracted text and dictionary.
    - If Similarity > 85%, auto-correct to dictionary term.
    - If Similarity < 60%, flag as "Unknown/Review Required".
- **Abbreviation Expansion:** Map `OD` → `Once Daily`, `TID` → `Three Times Daily`.

## F. Output Formatting

**JSON Schema:**

```json
{
  "prescription_id": "uuid",
  "doctor_name": "detected_text",
  "date": "YYYY-MM-DD",
  "drugs": [
    {
      "name": "Amoxicillin",
      "dosage": "500mg",
      "frequency": "1-0-1 (Twice Daily)",
      "duration": "5 days",
      "confidence": 0.92
    }
  ],
  "validation_warnings": []
}
```

---

# 4. Research Paper Contribution

**Research-Worthy Angles:**

1. **Hybrid Pipeline:** Propose a "Region-Aware Transformer" pipeline (YOLO + TrOCR + Medical Dictionary) that reduces Hallucinations common in pure End-to-End models.
2. **Abbreviation-Specific Attention:** Introduce a custom loss function that penalizes errors in dosage numbers/abbreviations more heavily than generic text.
3. **Domain Adaptation:** Show how fine-tuning on synthetic medical data improves performance on real-world noisy scripts (Domain Adaptation study).

**Experiments to Run:**

- **Ablation Study:** Accuracy *without* Preprocessing vs. *with* Preprocessing.
- **Model Comparison:** TrOCR vs. Tesseract 4.0 (Base) vs. CRNN.
- **Correction Impact:** CER/WER before and after the Validation Layer (this proves the value of the medical dictionary).

---

# 5. Evaluation Plan

## Metrics

1. **CER (Character Error Rate):** (S + D + I) / N (Substitutions, Deletions, Insertions).
2. **WER (Word Error Rate):** Same but for words.
3. **Information Extraction F1-Score:** Harmonic mean of Precision and Recall for entity slots (Drug Name, Dosage).
4. **Inference Time:** Average ms per page (aim for < 2 seconds).

## Evaluation Matrix

- **Scenario A:** Clean Scans (High contrast).
- **Scenario B:** Mobile Photos (Shadows, skew).
- **Scenario C:** "Doctor Cursive" (Extreme illegibility).

---

# 6. Patent-Friendly Novelty Plan

**Patentable Novelty ("The Inventive Step"):**

Standard OCR is not patentable. You must claim a **specific system/method**.

- **Idea 1: "Context-Aware Confidence Feedback Loop":** A method where the NLP layer feeds back into the OCR layer. If "Paracetamol" is detected with low confidence but "500mg" is high confidence, the system re-scans the drug name area with varying binarization thresholds to find a match.
- **Idea 2: "Layout-Invariant Prescription Segmentation":** A dynamic segmentation algorithm that identifies drug lines regardless of table lines or free-form writing using relative spatial coordinates.

**Sample Patent Claims (Headings):**

1. **System Claim:** "A system for automated extraction of structured medical data from unstructured handwritten prescription images comprising a dual-stage segmentation and recognition engine..."
2. **Method Claim:** "A computer-implemented method for validating pharmaceutical nomenclature in recognized handwritten text using fuzzy-logic mapping against a standardized pharmacopeia database..."
3. **Process Claim:** "A process for adaptive image preprocessing specifically for medical stationery containing watermarks..."

---

# 7. Deployment & Working Prototype Plan

## Backend (FastAPI)

- **Endpoints:**
    - `POST /upload`: Accepts image, returns task_id (Async processing).
    - `GET /status/{task_id}`: Polling for results.
    - `GET /result/{task_id}`: Returns final JSON.
- **Workers:** Use Celery or BackgroundTasks for the heavy ML inference so the API doesn't hang.

## Database

- **PostgreSQL:** Store user accounts, history.
- **MongoDB:** Store the flexible JSON results of parsed prescriptions.

## Frontend (React)

1. **Upload Screen:** Drag & Drop.
2. **Processing State:** Spinner/Progress bar.
3. **Correction Interface:** **(Critical for Demo)**
    - Display original image on left.
    - Display inputs on right.
    - Draw bounding boxes on image highlighting where the text came from.
    - Allow user to edit "Amox" to "Amoxicillin".
4. **Export:** Download as PDF/JSON.

---

# 8. Complete Team Workflow (5 Members)

| Role | Responsibilities | Handoff |
| --- | --- | --- |
| :--- | :--- | :--- |
| **Member 1: Data Lead** | Dataset sourcing, Synthetic Generation, Annotation (LabelImg/Roboflow), Preprocessing pipeline. | Delivers clean, annotated images to M2 & M3. |
| **Member 2: Detection Engineer** | Train YOLOv8 model to crop lines/regions. specific focus on layout analysis. | Delivers cropped line images to M3. |
| **Member 3: OCR Specialist** | HTR Model (TrOCR) training/tuning. The core "Reader". | Delivers raw string text to M4. |
| **Member 4: NLP & Validation** | Entity Extraction (NER), Dict Lookup, Fuzzy Matching, JSON structuring. | Delivers structured JSON to M5. |
| **Member 5: Full Stack Integration** | FastAPI Backend, React Frontend, Dockerize, Deployment. | Integrates all models into a web app. |

**Workflow Logic:**

- M1 builds dataset → M2 & M3 start training models in parallel.
- M2 finishes detection → passes logic to M5 for pipeline integration.
- M3 finishes OCR → M4 builds validation logic on top of OCR outputs.
- M5 connects the dots: `Image -> M1_Preproc -> M2_Detect -> M3_OCR -> M4_Post -> JSON`.

---

# 9. Week-by-Week Timeline

| Week | Phase | Key Tasks |
| --- | --- | --- |
| :--- | :--- | :--- |
| **W1** | **Setup & Data** | Project repo setup. Download IAM/RIMES. Generate 5k synthetic samples. |
| **W2** | **Preprocessing** | Implement Denoising, Skew correction. Annotation of 500 real images. |
| **W3** | **Detection** | Train YOLOv8 on layouts. Verify simple crop accuracy. |
| **W4** | **OCR Training** | Train TrOCR on IAM (Pretrain) + Synthetic Medical (Fine-tune). |
| **W5** | **NLP & Logic** | Implement NER extraction. Build Drug Dictionary lookup/correction. |
| **W6** | **Integration** | Connect YOLO + TrOCR + NLP. First end-to-end pipeline run. |
| **W7** | **App & UI** | Build React Frontend. Connect FastAPI. Visualize bounding boxes. |
| **W8** | **Final Polish** | Compute CER/WER metrics. Write Paper. Slide decks. Demo Video. |

---

# 10. Deliverables Checklist

## Code & Engineering

- [ ]  GitHub Repository (Well structured: `src/`, `models/`, `data/`, `notebooks/`)
- [ ]  `requirements.txt` / `docker-compose.yml`
- [ ]  Pre-trained weights (`best_[yolo.pt](http://yolo.pt)`, `trocr_finetuned.pth`)
- [ ]  Working REST API + Frontend URL

## Documentation (Submission)

- [ ]  **Final Project Report:** Chapters: Abstract, Intro, Lit Review, Methodology, Results, Conclusion.
- [ ]  **Research Paper:** IEEE Double Column Format (aim for 4-6 pages).
- [ ]  **User Manual:** How to run the app.

## Presentation

- [ ]  **PPT Deck:** 15-20 Slides (Problem -> Solution -> Tech -> Demo -> Results).
- [ ]  **Demo Video:** 2 minutes. Screen recording of uploading a complex script and it working perfectly.

## Patent

- [ ]  **Invention Disclosure Form:** Draft containing the novelty points and claims.