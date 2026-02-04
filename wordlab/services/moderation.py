"""
Gemini AI–based content moderation service for WordLab.

Performs automated classification of user comments using
Google Gemini 2.5 Flash model. Designed for production use:
  • strict error handling and fallbacks
  • minimal prompt for low latency
  • detailed logging (INFO / ERROR levels)
  • backward-compatible AIModerator class
"""

import os
import logging
from typing import Literal, Tuple
from dotenv import load_dotenv
import google.generativeai as genai


load_dotenv()
API_KEY = os.getenv("GEMINI_MODERATION_KEY")
if not API_KEY:
    raise RuntimeError("❌ Environment variable GEMINI_MODERATION_KEY is missing.")

genai.configure(api_key=API_KEY)

logger = logging.getLogger("wordlab.moderation")
logger.setLevel(logging.INFO)

MODEL_ID = "models/gemini-2.5-flash" 
ModerationVerdict = Literal["approve", "shadow", "mute"]


model = genai.GenerativeModel(MODEL_ID)

def moderate_comment(comment: str) -> Tuple[ModerationVerdict, dict]:
    """
    Analyze a comment using Gemini and return a moderation verdict.

    Returns:
        ("mute", {...})   – obscene / hateful / sexual
        ("shadow", {...}) – rude / spam / trolling
        ("approve", {...})– acceptable comment
    """
    comment = (comment or "").strip()
    if not comment:
        return "approve", {"reason": "empty_comment"}

    prompt = (
        "You are a strict content-moderation system.\n"
        "Classify the following comment as exactly one of:\n"
        "- 'mute'   → obscene, sexual, or hateful\n"
        "- 'shadow' → rude, spammy, or trolling\n"
        "- 'approve'→ neutral or acceptable\n\n"
        f"Comment: {comment}"
    )

    try:
        response = model.generate_content(prompt)
        verdict = (response.text or "").strip().lower()

        if verdict not in ("approve", "shadow", "mute"):
            verdict = "approve"

        logger.info(
            f"[Gemini moderation] verdict={verdict} "
            f"| model={MODEL_ID} | sample={comment[:60]!r}"
        )
        return verdict, {"reason": "gemini_ok", "model": MODEL_ID}

    except Exception as exc:
        logger.exception("Gemini moderation failed: %s", exc)
        return "approve", {"reason": "exception", "error": str(exc)}

class AIModerator:
    """
    Wrapper for backward compatibility with legacy Django views.

    Example:
        AI = AIModerator()
        verdict, meta = AI.moderate_comment("some comment")
    """

    def __init__(self) -> None:
        logger.info("✅ AIModerator initialized using %s", MODEL_ID)

    def moderate_comment(
        self, comment: str, context: str = ""
    ) -> Tuple[ModerationVerdict, dict]:
        return moderate_comment(comment)
