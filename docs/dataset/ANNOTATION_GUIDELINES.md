# Annotation Guidelines – ScriptCare

## Overview
All annotators must read this guide before starting. Consistent annotation is critical for model training quality.

---

## 7 Classes to Annotate

| Class ID | Name | What to Include |
|----------|------|-----------------|
| 1 | **header** | Clinic/hospital name, address, phone, logo |
| 2 | **doctor_info** | Doctor name, qualifications (MBBS, MD), reg. number, specialty |
| 3 | **drug_line** | Complete medication line: drug name + dose + frequency + duration |
| 4 | **dosage_line** | Dosage on a separate line (e.g., "500mg") |
| 5 | **duration_line** | Duration on a separate line (e.g., "7 days") |
| 6 | **signature** | Doctor's handwritten signature and date area |
| 7 | **instructions** | Patient instructions (e.g., "Take after food", "Avoid alcohol") |

---

## Bounding Box Rules

1. **Draw tight boxes** – include all characters, minimal whitespace
2. **One box per region** – if drug name + dosage are on one line, make it one `drug_line` box
3. **No overlapping boxes** – each pixel should belong to at most one box
4. **Include ALL visible text** – minimum 95% of visible text must be annotated
5. **Multi-line regions** – use one tall box if content is clearly related (e.g., multi-line instructions)

---

## Transcription Rules

- Write **exactly** what you see, including abbreviations (BD, TDS, OD)
- Do **NOT** correct misspellings – preserve the original
- Use `???` for **illegible** text
- Maintain original capitalization
- Example: `Tab Amoxicln 500mg BD x 7dys` (with typos, as written)

---

## Common Mistakes to Avoid

❌ Drawing loose bounding boxes with lots of empty space  
❌ Skipping illegible text (annotate with "???")  
❌ Correcting spelling in transcriptions  
❌ Creating overlapping boxes for the same region  
❌ Missing the Rx symbol (include in `doctor_info` or a separate annotation)

---

## Quality Control

- 10% of annotations randomly audited by Person 1
- Inter-annotator agreement target: **κ > 0.8** (Cohen's kappa)
- Batches with <90% accuracy must be re-annotated
- Flag uncertain cases for Person 1 review

---

## Annotation Workflow

1. Open Label Studio at http://localhost:8080
2. Select project: "ScriptCare Prescription Annotation"
3. For each image: draw all bounding boxes → add class label → add text transcription
4. Click Submit when done
5. Target: 300 images per person per day (annotation sprint in Weeks 1–2)
