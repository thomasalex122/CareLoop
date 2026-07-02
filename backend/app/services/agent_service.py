"""
CareLoop — Agent Service (Gemini)
Handles:
  1. Prescription photo → structured JSON (OCR + entity extraction)
  2. Patient reply → sentiment + severity detection
  3. Staff agent chat (Cognee recall + Gemini reasoning)
  4. Follow-up message generation

Uses round-robin across GEMINI_API_KEY and GEMINI_API_KEY_2 to
double effective free-tier RPM headroom.
"""

import json
import logging
import asyncio
import base64
from typing import Optional
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

import google.generativeai as genai
from google.api_core.exceptions import ResourceExhausted

from app.config import settings

logger = logging.getLogger(__name__)

# ── Round-robin key selector ────────────────────────────────────────────────

_key_index = 0
_api_keys = [k for k in [settings.gemini_api_key, settings.gemini_api_key_2] if k]


def _get_client() -> genai.GenerativeModel:
    global _key_index
    key = _api_keys[_key_index % len(_api_keys)]
    _key_index += 1
    genai.configure(api_key=key)
    return genai.GenerativeModel(settings.gemini_model)


# ── Retry decorator (handles 429 rate limit gracefully) ────────────────────

def _gemini_retry():
    return retry(
        retry=retry_if_exception_type(ResourceExhausted),
        wait=wait_exponential(multiplier=2, min=4, max=60),
        stop=stop_after_attempt(4),
    )


# ── 1. Prescription OCR ────────────────────────────────────────────────────

@_gemini_retry()
async def extract_prescription(image_bytes: bytes, mime_type: str = "image/jpeg") -> dict:
    """
    Send a prescription photo to Gemini Vision.
    Returns a structured dict with diagnosis, medications, tests, follow-up date.
    Falls back to empty dict on failure.
    """
    model = _get_client()

    prompt = """You are a medical data extraction assistant. 
Analyze this handwritten or printed prescription image and extract all information.

Return ONLY a valid JSON object with this exact structure (no markdown, no explanation):
{
  "diagnosis": "Type 2 Diabetes",
  "medications": [
    {"name": "Metformin", "dose": "500mg", "frequency": "2x/day with meals"}
  ],
  "tests_ordered": ["HbA1c", "CBC"],
  "instructions": "Take medication with food. Avoid alcohol.",
  "follow_up_date": "2026-07-24"
}

Rules:
- If a field is not present in the prescription, use null.
- follow_up_date must be in YYYY-MM-DD format or null.
- medications is an array of objects.
- tests_ordered is an array of strings.
- Return ONLY the JSON object, nothing else."""

    image_part = {
        "inline_data": {
            "mime_type": mime_type,
            "data": base64.b64encode(image_bytes).decode("utf-8"),
        }
    }

    try:
        response = await asyncio.get_event_loop().run_in_executor(
            None,
            lambda: model.generate_content([prompt, image_part])
        )
        text = response.text.strip()
        # Strip markdown code fences if model adds them
        if text.startswith("```"):
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:]
        return json.loads(text)
    except json.JSONDecodeError as e:
        logger.error(f"Gemini OCR returned invalid JSON: {e}")
        return {}
    except Exception as e:
        logger.error(f"Gemini OCR failed: {e}")
        return {}


# ── 2. Sentiment detection ─────────────────────────────────────────────────

@_gemini_retry()
async def detect_sentiment(text: str) -> dict:
    """
    Classify a patient reply into sentiment + severity.
    Returns {"sentiment": "negative", "severity": "low", "summary": "..."}
    """
    model = _get_client()

    prompt = f"""Analyze this patient reply to a follow-up health message.

Patient reply: "{text}"

Return ONLY a valid JSON object:
{{
  "sentiment": "positive" | "neutral" | "negative",
  "severity": "low" | "medium" | "high" | null,
  "is_side_effect": true | false,
  "needs_staff_attention": true | false,
  "auto_response": "A helpful, empathetic response to the patient (1-3 sentences). If severity is high, say staff will reach out shortly.",
  "summary": "One sentence staff summary of this reply"
}}

Rules:
- severity is only set if sentiment is negative, otherwise null
- severity high = emergency symptoms, chest pain, severe reactions
- severity medium = significant side effects, missed medication, distress
- severity low = mild discomfort, minor questions
- needs_staff_attention = true if severity is medium or high
- Return ONLY the JSON object."""

    try:
        response = await asyncio.get_event_loop().run_in_executor(
            None,
            lambda: model.generate_content(prompt)
        )
        text_out = response.text.strip()
        if text_out.startswith("```"):
            text_out = text_out.split("```")[1]
            if text_out.startswith("json"):
                text_out = text_out[4:]
        return json.loads(text_out)
    except Exception as e:
        logger.error(f"Sentiment detection failed: {e}")
        return {
            "sentiment": "neutral",
            "severity": None,
            "is_side_effect": False,
            "needs_staff_attention": False,
            "auto_response": "Thank you for your reply. We'll check in with you soon.",
            "summary": text[:100],
        }


# ── 3. Staff agent chat ────────────────────────────────────────────────────

@_gemini_retry()
async def agent_chat(question: str, context: str, patient_name: Optional[str] = None) -> str:
    """
    Answer a staff question using Cognee-recalled context + Gemini reasoning.
    """
    model = _get_client()

    system = f"""You are CareLoop, an AI medical care assistant for a clinic.
You have access to patient memory context retrieved from the clinic's knowledge graph.
Answer the staff's question based on the context. Be concise, accurate, and helpful.
If you don't have enough information, say so — never hallucinate clinical details.
{"Focus on patient: " + patient_name if patient_name else ""}"""

    prompt = f"""Context from patient memory:
---
{context or "No context available."}
---

Staff question: {question}

Provide a helpful, accurate answer based on the context above."""

    try:
        response = await asyncio.get_event_loop().run_in_executor(
            None,
            lambda: model.generate_content([system, prompt])
        )
        return response.text.strip()
    except Exception as e:
        logger.error(f"Agent chat failed: {e}")
        return "I'm having trouble accessing patient memory right now. Please try again."


# ── 4. Generate follow-up message ─────────────────────────────────────────

@_gemini_retry()
async def generate_followup_message(
    message_type: str,
    patient_name: str,
    context: dict,
) -> str:
    """
    Generate a personalized follow-up message for a patient.
    message_type: 'instruction' | 'check_in' | 'reminder'
    """
    model = _get_client()

    templates = {
        "instruction": f"Write a warm, clear post-visit care instructions message for {patient_name}. Include their diagnosis, medications, and any tests ordered. Keep it friendly and easy to understand.",
        "check_in": f"Write a caring check-in message for {patient_name} asking how they are feeling with their new medication/treatment. Keep it brief and warm.",
        "reminder": f"Write a gentle reminder for {patient_name} to complete their medical test or attend their follow-up appointment. Keep it friendly.",
    }

    prompt = f"""{templates.get(message_type, templates['check_in'])}

Patient context:
- Diagnosis: {context.get('diagnosis', 'Not specified')}
- Medications: {', '.join([m.get('name', '') for m in (context.get('medications') or [])]) or 'None'}
- Tests ordered: {', '.join(context.get('tests_ordered') or []) or 'None'}
- Follow-up date: {context.get('follow_up_date', 'Not scheduled')}

Write ONLY the message text (no subject line, no extra formatting). Maximum 3-4 sentences."""

    try:
        response = await asyncio.get_event_loop().run_in_executor(
            None,
            lambda: model.generate_content(prompt)
        )
        return response.text.strip()
    except Exception as e:
        logger.error(f"Follow-up message generation failed: {e}")
        # Fallback templates
        fallbacks = {
            "instruction": f"Hi {patient_name}! Here are your care instructions from today's visit. Please take your medications as prescribed and don't hesitate to reach out if you have questions.",
            "check_in": f"Hi {patient_name}, just checking in to see how you're feeling. How are things going with your treatment?",
            "reminder": f"Hi {patient_name}! This is a friendly reminder about your upcoming medical appointment or test. Please let us know if you need to reschedule.",
        }
        return fallbacks.get(message_type, f"Hi {patient_name}, checking in from the clinic.")


# ── 5. Generate insights summary ──────────────────────────────────────────

@_gemini_retry()
async def generate_insights_summary(raw_cognee_data: str) -> str:
    """Format raw Cognee cross-patient recall into readable clinic insights."""
    model = _get_client()

    prompt = f"""You are analyzing aggregated, anonymized patient data for a medical clinic.
Based on the following knowledge graph data, identify actionable insights and patterns.

Data:
{raw_cognee_data[:3000]}

Format your response as a JSON array of insight objects:
[
  {{
    "title": "Metformin Compliance Pattern",
    "description": "Patients who receive Day 3 nausea reassurance have 90% follow-up return rate.",
    "suggestion": "Enable auto-reassurance messages for all Metformin patients on Day 3.",
    "category": "medication",
    "impact": "high"
  }}
]

Return 3-5 insights. Return ONLY the JSON array."""

    try:
        response = await asyncio.get_event_loop().run_in_executor(
            None,
            lambda: model.generate_content(prompt)
        )
        return response.text.strip()
    except Exception as e:
        logger.error(f"Insights generation failed: {e}")
        return "[]"
