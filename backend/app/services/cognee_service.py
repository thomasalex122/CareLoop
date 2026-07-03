"""
CareLoop — Cognee Cloud Service
All Cognee memory operations using the Cognee 1.2.2 Python SDK.

Cognee 1.2.2 Cloud setup:
- Set COGNEE_API_KEY env var → SDK reads it automatically
- For Cloud: point to tenant URL via cognee.config.cognee_dir or base_url

Four-verb API: remember() / recall() / improve() / forget()
remember() = ingestion + graph building in one call (no separate cognify step)
"""

import asyncio
import logging
import json
from typing import Optional
from app.config import settings

logger = logging.getLogger(__name__)

# ── Lazy import to avoid startup cost ──────────────────────────────────────

_cognee = None


def _get_cognee():
    global _cognee
    if _cognee is None:
        try:
            import cognee
            import os
            # Cognee reads LLM_API_KEY from env; we set COGNEE_API_KEY for cloud auth
            os.environ.setdefault("COGNEE_API_KEY", settings.cognee_api_key)
            os.environ.setdefault("LLM_API_KEY", settings.gemini_api_key)
            os.environ.setdefault("LLM_MODEL", "gemini/gemini-2.5-flash")
            os.environ.setdefault("LLM_PROVIDER", "gemini")
            os.environ.setdefault("EMBEDDING_PROVIDER", "gemini")
            os.environ.setdefault("EMBEDDING_MODEL", "gemini/text-embedding-004")
            os.environ.setdefault("EMBEDDING_API_KEY", settings.gemini_api_key)
            _cognee = cognee
        except ImportError as e:
            logger.error(f"cognee not installed: {e}")
            raise
    return _cognee


# ── Core memory operations ──────────────────────────────────────────────────

async def remember(data: dict | str, patient_id: str) -> bool:
    """
    Ingest + graph data into a patient's isolated Cognee dataset.
    remember() handles ingestion, chunking, entity extraction, and graph
    building in a single call — no separate cognify step needed.
    """
    dataset_name = f"patient_{patient_id}"
    try:
        cognee = _get_cognee()
        if isinstance(data, dict):
            content = json.dumps(data, default=str)
        else:
            content = str(data)

        await cognee.remember(content, dataset_name=dataset_name)
        logger.info(f"[Cognee] remembered → dataset={dataset_name}")
        return True
    except Exception as e:
        logger.error(f"[Cognee] remember() failed for {patient_id}: {e}")
        return False  # Non-fatal — never crash the main flow


async def recall(query: str, patient_id: Optional[str] = None) -> str:
    """
    Retrieve memory. Cognee auto-routes between graph traversal and
    semantic similarity — you don't need to specify.
    """
    try:
        cognee = _get_cognee()
        kwargs = {}
        if patient_id:
            kwargs["datasets"] = [f"patient_{patient_id}"]

        results = await cognee.recall(query, **kwargs)

        if not results:
            return ""
        if isinstance(results, list):
            parts = []
            for r in results:
                if hasattr(r, "text"):
                    parts.append(r.text)
                elif hasattr(r, "content"):
                    parts.append(r.content)
                else:
                    parts.append(str(r))
            return "\n\n".join(parts)
        return str(results)
    except Exception as e:
        logger.error(f"[Cognee] recall() failed: {e}")
        return ""


async def improve() -> bool:
    """
    Re-weight the knowledge graph from accumulated interactions.
    Run nightly via APScheduler to surface cross-patient patterns.
    """
    try:
        cognee = _get_cognee()
        await cognee.improve()
        logger.info("[Cognee] improve() completed successfully")
        return True
    except Exception as e:
        logger.error(f"[Cognee] improve() failed: {e}")
        return False


async def forget_patient(patient_id: str) -> bool:
    """
    Surgically remove a patient's dataset from the knowledge graph.
    Use for GDPR deletion requests or demo data cleanup.
    """
    dataset_name = f"patient_{patient_id}"
    try:
        cognee = _get_cognee()
        await cognee.forget(dataset=dataset_name)
        logger.info(f"[Cognee] forget() completed → dataset={dataset_name}")
        return True
    except Exception as e:
        logger.error(f"[Cognee] forget() failed for {patient_id}: {e}")
        return False


async def recall_insights() -> str:
    """
    Cross-patient recall for the Insights page.
    Queries across ALL patient datasets simultaneously.
    """
    queries = [
        "What medications have the highest patient compliance? Which patients reported side effects?",
        "What follow-up message patterns correlate with patients returning for follow-up visits?",
        "What are the most common diagnoses and what symptoms do patients typically report?",
        "Which patients reported negative sentiment? What was the context?",
    ]

    all_results = []
    for query in queries:
        result = await recall(query, patient_id=None)
        if result and result.strip():
            all_results.append(f"Topic: {query}\n{result}")
        await asyncio.sleep(0.5)  # Small buffer between recall calls

    return "\n\n---\n\n".join(all_results) if all_results else "No cross-patient data available yet."
