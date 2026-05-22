"""
whatsapp_bot.py — ScriptCare WhatsApp Bot (Twilio integration)

Handles incoming WhatsApp messages via Twilio webhook.
Processes prescription images through the ScriptCare pipeline
and sends formatted multi-message analysis back to user.

Setup: Set TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_WHATSAPP_FROM in .env
"""
from __future__ import annotations

import io
import logging
import os
import tempfile
import time
import uuid
from pathlib import Path
from typing import Any, Dict, Optional

logger = logging.getLogger("scriptcare.whatsapp")

# ── Twilio client (lazy load) ──────────────────────────────────────────────────
_twilio_client = None

def _get_twilio_client():
    global _twilio_client
    if _twilio_client is not None:
        return _twilio_client
    try:
        from twilio.rest import Client
        sid   = os.getenv("TWILIO_ACCOUNT_SID", "")
        token = os.getenv("TWILIO_AUTH_TOKEN", "")
        if not sid or not token:
            logger.warning("[whatsapp] Twilio credentials not set in .env")
            return None
        _twilio_client = Client(sid, token)
        logger.info("[whatsapp] Twilio client initialized")
        return _twilio_client
    except ImportError:
        logger.error("[whatsapp] twilio package not installed: pip install twilio")
        return None
    except Exception as e:
        logger.error(f"[whatsapp] Twilio init failed: {e}")
        return None


TWILIO_FROM = os.getenv("TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886")  # Twilio sandbox default


def send_whatsapp_message(to_number: str, message: str) -> bool:
    """Send a WhatsApp text message via Twilio."""
    client = _get_twilio_client()
    if not client:
        logger.warning(f"[whatsapp] Cannot send — no Twilio client. Message: {message[:80]}")
        return False
    try:
        to = to_number if to_number.startswith("whatsapp:") else f"whatsapp:{to_number}"
        client.messages.create(body=message, from_=TWILIO_FROM, to=to)
        return True
    except Exception as e:
        logger.error(f"[whatsapp] Send failed to {to_number}: {e}")
        return False


def download_media(media_url: str) -> Optional[bytes]:
    """Download media file from Twilio media URL (requires auth)."""
    try:
        import requests
        sid   = os.getenv("TWILIO_ACCOUNT_SID", "")
        token = os.getenv("TWILIO_AUTH_TOKEN", "")
        resp = requests.get(media_url, auth=(sid, token), timeout=30)
        resp.raise_for_status()
        return resp.content
    except Exception as e:
        logger.error(f"[whatsapp] Media download failed: {e}")
        return None


def handle_incoming_message(
    from_number: str,
    body: str,
    media_url: Optional[str],
    media_type: Optional[str],
    run_pipeline_fn,       # callable: (image_path: Path, report_id: str) -> dict
    enrich_fn,             # callable: (medications, unavailable) -> list
    generate_report_fn,    # callable: (medications, prescription_id) -> dict
) -> Dict[str, Any]:
    """
    Main handler for incoming WhatsApp messages.

    Args:
        from_number:       Sender's WhatsApp number (e.g. 'whatsapp:+91xxxxxxxxxx')
        body:              Text body of the message
        media_url:         URL to attached media (prescription image)
        media_type:        MIME type of media
        run_pipeline_fn:   ScriptCare pipeline function
        enrich_fn:         Medication enrichment function
        generate_report_fn: Analysis report generator

    Returns:
        dict with 'status' and 'messages_sent' count
    """
    from . import bot_responses as BR

    body_clean = (body or "").strip().upper()

    # ── Handle text commands ───────────────────────────────────────────────────
    if body_clean == "HELP":
        send_whatsapp_message(from_number, BR.HELP_MESSAGE)
        return {"status": "help_sent", "messages_sent": 1}

    if body_clean == "STATUS":
        status_msg = (
            "✅ *ScriptCare Status*\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "🟢 System: Online\n"
            "🟢 AI Pipeline: Ready\n"
            "🟢 WhatsApp Bot: Active\n\n"
            "Send a prescription image to begin! 📸"
        )
        send_whatsapp_message(from_number, status_msg)
        return {"status": "status_sent", "messages_sent": 1}

    # ── Handle image messages ──────────────────────────────────────────────────
    if media_url and media_type and media_type.startswith("image/"):
        # 1. Acknowledge
        send_whatsapp_message(from_number, BR.PROCESSING_START())
        time.sleep(2)

        # 2. Download image
        image_bytes = download_media(media_url)
        if not image_bytes:
            send_whatsapp_message(from_number, BR.ERROR_MESSAGE("Could not download your image. Please try again."))
            return {"status": "media_download_failed", "messages_sent": 2}

        # 3. Save to temp file
        ext = ".jpg" if "jpeg" in media_type or "jpg" in media_type else ".png"
        report_id = str(uuid.uuid4())[:8]

        with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp:
            tmp.write(image_bytes)
            tmp_path = Path(tmp.name)

        # 4. Run pipeline
        send_whatsapp_message(from_number, BR.PROCESSING_UPDATE(1))
        try:
            t0 = time.time()
            pipeline_output = run_pipeline_fn(tmp_path, report_id)
            medications_raw = pipeline_output.get("medications", [])
            enriched = enrich_fn(medications_raw, [])
            processing_time = time.time() - t0
        except Exception as e:
            logger.error(f"[whatsapp] Pipeline failed: {e}")
            send_whatsapp_message(from_number, BR.ERROR_MESSAGE(str(e)))
            tmp_path.unlink(missing_ok=True)
            return {"status": "pipeline_failed", "messages_sent": 3}
        finally:
            tmp_path.unlink(missing_ok=True)

        # 5. Generate report
        try:
            report = generate_report_fn(enriched, report_id, processing_time)
        except Exception as e:
            logger.error(f"[whatsapp] Report generation failed: {e}")
            report = {"overview": {}, "medication_details": [], "treatment_schedule": {},
                     "lifestyle": {}, "warnings": [], "report_id": f"RPT-{report_id}"}

        messages_sent = 2

        # 6. Send analysis complete + summary
        send_whatsapp_message(from_number, BR.ANALYSIS_COMPLETE(report))
        messages_sent += 1
        time.sleep(1)

        # 7. Send each medication card
        med_details = report.get("medication_details", [])
        if med_details:
            meds_header = f"💊 *YOUR MEDICATIONS ({len(med_details)} found):*\n━━━━━━━━━━━━━━━━━━━━━━━━"
            send_whatsapp_message(from_number, meds_header)
            messages_sent += 1
            time.sleep(0.5)

            for med in med_details[:5]:  # cap at 5 to avoid WhatsApp spam
                card = BR.MEDICATION_CARD(med, med["index"])
                send_whatsapp_message(from_number, card)
                messages_sent += 1
                time.sleep(0.5)
        else:
            send_whatsapp_message(from_number, "⚠️ No medications could be extracted from the image. Please ensure the prescription is clear and well-lit.")
            messages_sent += 1

        # 8. Treatment schedule
        schedule = report.get("treatment_schedule", {})
        send_whatsapp_message(from_number, BR.SCHEDULE_MESSAGE(schedule))
        messages_sent += 1
        time.sleep(0.5)

        # 9. Warnings / precautions
        warnings = report.get("warnings", [])
        send_whatsapp_message(from_number, BR.WARNINGS_MESSAGE(warnings))
        messages_sent += 1
        time.sleep(0.5)

        # 10. Lifestyle tips
        lifestyle = report.get("lifestyle", {})
        send_whatsapp_message(from_number, BR.LIFESTYLE_MESSAGE(lifestyle))
        messages_sent += 1
        time.sleep(0.5)

        # 11. Footer / options
        send_whatsapp_message(from_number, BR.FOOTER_MESSAGE(report.get("report_id", report_id)))
        messages_sent += 1

        return {"status": "analysis_complete", "messages_sent": messages_sent, "report_id": report_id}

    # ── Unknown message ────────────────────────────────────────────────────────
    # If no image and not a command, send welcome
    send_whatsapp_message(from_number, BR.WELCOME_MESSAGE)
    return {"status": "welcome_sent", "messages_sent": 1}
