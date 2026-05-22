"""
bot_responses.py — WhatsApp message templates for ScriptCare bot.
"""
from typing import List, Dict, Any

WELCOME_MESSAGE = (
    "👋 *Welcome to ScriptCare AI!*\n\n"
    "I'm your personal prescription assistant. 📋\n\n"
    "📸 *Just send me a photo of your prescription* and I'll analyze it for you!\n\n"
    "I'll provide:\n"
    "💊 Medication details & dosage\n"
    "⚠️ Important precautions\n"
    "📅 Treatment schedule\n"
    "💡 Lifestyle advice\n\n"
    "Type *HELP* anytime for more options."
)

def PROCESSING_START() -> str:
    return (
        "✨ *Thanks for sharing your prescription!*\n\n"
        "I'm analyzing it right away. This usually takes 1-2 minutes.\n\n"
        "🔍 Starting analysis...\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "_I'll send you the results shortly. Sit tight!_ ☕"
    )

def PROCESSING_UPDATE(step: int) -> str:
    steps = [
        "🔍 Analyzing document structure...",
        "📑 Extracting key information...",
        "💊 Identifying medications...",
        "🎯 Validating drug names...",
        "📊 Generating your report...",
    ]
    msg = steps[min(step, len(steps) - 1)]
    return f"{msg}\n_Please wait..._"

def ANALYSIS_COMPLETE(report: Dict[str, Any]) -> str:
    overview = report.get("overview", {})
    n = overview.get("total_medications", 0)
    duration = overview.get("treatment_duration_days")
    dur_str = f"{duration} days" if duration else "Not specified"

    return (
        f"✅ *Analysis Complete!*\n\n"
        f"📋 *PRESCRIPTION SUMMARY*\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"💊 Total Medications: *{n}*\n"
        f"📅 Duration: *{dur_str}*\n"
        f"🏷️ Type: *{overview.get('prescription_type', 'N/A')}*\n"
        f"📊 Complexity: *{overview.get('complexity', 'N/A')}*\n\n"
        f"📝 _{overview.get('summary', '')}_"
    )

def MEDICATION_CARD(med: Dict[str, Any], index: int) -> str:
    emoji_nums = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"]
    num = emoji_nums[index - 1] if index <= 10 else f"{index}."

    name = med.get("drug_name", "Unknown")
    generic = med.get("generic_name", "")
    drug_class = med.get("drug_class", "")
    dosage = med.get("dosage", "")
    freq = med.get("frequency_expanded", med.get("frequency", ""))
    duration = med.get("duration", "")
    purpose = med.get("purpose", "")
    timing = med.get("timing_instruction", "")

    lines = [f"{num} *{name}*"]
    if generic and generic.lower() != name.lower():
        lines.append(f"   _Generic: {generic}_")
    if drug_class:
        lines.append(f"   🏷️ {drug_class}")
    if dosage:
        lines.append(f"   📌 Dose: {dosage}")
    if freq:
        lines.append(f"   ⏰ Frequency: {freq}")
    if duration:
        lines.append(f"   📅 Duration: {duration}")
    if timing:
        lines.append(f"   🍽️ Take: {timing}")
    if purpose:
        lines.append(f"   ℹ️ _{purpose}_")

    precautions = med.get("precautions", [])
    if precautions:
        lines.append(f"   ⚠️ Note: {precautions[0]}")

    return "\n".join(lines)

def WARNINGS_MESSAGE(warnings: List[Dict]) -> str:
    if not warnings:
        return (
            "✅ *SAFETY ALERTS*\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "No significant interactions detected.\n"
            "All prescribed medications appear safe to take together."
        )

    lines = ["⚠️ *IMPORTANT PRECAUTIONS*", "━━━━━━━━━━━━━━━━━━━━━━━━"]
    for w in warnings[:3]:  # limit to 3 for WhatsApp readability
        drug = w.get("drug", "")
        precautions = w.get("precautions", [])
        if precautions:
            lines.append(f"\n*{drug}:*")
            for p in precautions[:2]:
                lines.append(f"  • {p}")

    return "\n".join(lines)

def LIFESTYLE_MESSAGE(lifestyle: Dict) -> str:
    lines = ["💡 *HEALTH TIPS*", "━━━━━━━━━━━━━━━━━━━━━━━━"]

    avoid = lifestyle.get("avoid", [])
    if avoid:
        lines.append("\n🚫 *Avoid:*")
        for item in avoid[:3]:
            lines.append(f"  • {item}")

    take = lifestyle.get("take", [])
    if take:
        lines.append("\n✅ *Helpful:*")
        for item in take[:3]:
            lines.append(f"  • {item}")

    general = lifestyle.get("general", [])
    if general:
        lines.append("\n📌 *General:*")
        for item in general[:3]:
            lines.append(f"  • {item}")

    return "\n".join(lines)

def SCHEDULE_MESSAGE(schedule: Dict) -> str:
    lines = ["📅 *YOUR MEDICATION SCHEDULE*", "━━━━━━━━━━━━━━━━━━━━━━━━"]

    slot_labels = {
        "morning_before_breakfast": "🌅 Morning (Before Breakfast)",
        "morning_after_breakfast": "☀️ Morning (After Breakfast)",
        "afternoon_after_lunch": "🌤️ Afternoon (After Lunch)",
        "evening_after_dinner": "🌙 Evening (After Dinner)",
        "bedtime": "🌛 Bedtime",
        "as_needed": "💊 As Needed (SOS)",
    }

    has_entries = False
    for slot_key, label in slot_labels.items():
        meds = schedule.get(slot_key, [])
        if meds:
            has_entries = True
            lines.append(f"\n{label}:")
            for m in meds:
                dose = f" — {m['dose']}" if m.get("dose") else ""
                lines.append(f"  ☐ {m['name']}{dose}")

    if not has_entries:
        lines.append("Follow your doctor's prescribed schedule.")

    lines.append("\n📱 _Set reminders on your phone to never miss a dose!_")
    return "\n".join(lines)

def FOOTER_MESSAGE(report_id: str) -> str:
    return (
        f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"📄 Report ID: `{report_id}`\n\n"
        f"Type *PDF* for downloadable report\n"
        f"Type *HELP* for more options\n\n"
        f"⚕️ *ScriptCare AI* | Your Health Assistant\n"
        f"⚖️ _Not a substitute for professional medical advice._"
    )

HELP_MESSAGE = (
    "🆘 *ScriptCare Help Menu*\n"
    "━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
    "📸 *Send a photo* — Analyze a prescription\n"
    "*PDF* — Get PDF report of last analysis\n"
    "*STATUS* — Check system status\n"
    "*HELP* — Show this menu\n\n"
    "━━━━━━━━━━━━━━━━━━━━━━━━\n"
    "⚕️ _ScriptCare AI — Powered by Vision AI_"
)

def ERROR_MESSAGE(reason: str = "") -> str:
    return (
        "❌ *Analysis Failed*\n\n"
        f"_{reason or 'Something went wrong. Please try again.'}_\n\n"
        "💡 Tips:\n"
        "  • Make sure the prescription is clearly visible\n"
        "  • Good lighting helps accuracy\n"
        "  • Avoid blurry or angled photos\n\n"
        "Please try sending the image again! 📸"
    )
