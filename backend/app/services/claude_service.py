"""Claude API service"""

import re
from typing import Dict, Any
from anthropic import Anthropic
from fastapi import HTTPException

from ..config import config
from ..prompts import SYSTEM_PROMPT
from ..prompts.claude_prompt import build_user_prompt


class ClaudeService:
    """Service for Claude API interactions"""

    def __init__(self):
        if not config.ANTHROPIC_API_KEY:
            raise ValueError(
                "ANTHROPIC_API_KEY not set. Please configure it in .env file"
            )
        self.client = Anthropic(api_key=config.ANTHROPIC_API_KEY)
        self.models = config.CLAUDE_MODELS

    def translate_to_polars(
        self, user_query: str, filename: str, schema_info: Dict[str, Any]
    ) -> str:
        """Translate natural language query to Polars code"""
        user_prompt = build_user_prompt(user_query, filename, schema_info)

        try:
            # Try different models in order of preference
            message = None
            last_error = None

            for model in self.models:
                try:
                    message = self.client.messages.create(
                        model=model,
                        max_tokens=2000,
                        system=SYSTEM_PROMPT,
                        messages=[{"role": "user", "content": user_prompt}],
                    )
                    break  # Success, exit loop
                except Exception as e:
                    last_error = e
                    continue

            if message is None:
                raise HTTPException(
                    status_code=500,
                    detail=f"Aucun modèle Claude disponible. Dernière erreur : {str(last_error)}",
                )

            # Extract response
            response_text = message.content[0].text.strip()

            # Check if it's a refusal
            if response_text.upper().startswith("REFUS:"):
                reason = (
                    response_text.replace("REFUS:", "").replace("refus:", "").strip()
                )
                raise HTTPException(status_code=400, detail=f"Requête refusée : {reason}")

            # Clean code (remove ```python and ```)
            code = re.sub(r"```python\n?", "", response_text)
            code = re.sub(r"```\n?", "", code)
            code = code.strip()

            return code

        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Erreur lors de la traduction avec Claude : {str(e)}",
            )
