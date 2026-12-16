import os
from pathlib import Path

import google.generativeai as genai
from dotenv import load_dotenv

_BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
_PROJECT_ROOT = _BACKEND_DIR.parent
_PLACEHOLDER_KEYS = {"your_key_here", "your_gemini_api_key_here", "replace_with_key"}


class LLMConfigurationError(RuntimeError):
    """Raised when GEMINI_API_KEY is missing or invalidly configured."""


class LLMGenerationError(RuntimeError):
    """Raised when the Gemini API request fails or returns no content."""


class GeminiLLM:
    """Wrapper around Google Gemini GenerativeModel with environment validation."""

    def __init__(self, model_name: str | None = None):
        load_dotenv(_PROJECT_ROOT / ".env")
        load_dotenv(_BACKEND_DIR / ".env")
        self.model_name = (
            model_name or os.getenv("GEMINI_MODEL", "").strip() or "models/gemini-2.5-flash"
        )

    def _get_configured_model(self):
        load_dotenv(_PROJECT_ROOT / ".env")
        load_dotenv(_BACKEND_DIR / ".env")
        api_key = os.getenv("GEMINI_API_KEY", "").strip()
        if not api_key or api_key in _PLACEHOLDER_KEYS:
            raise LLMConfigurationError(
                "GEMINI_API_KEY is missing or still set to a placeholder. "
                "Add your Gemini API key in .env to enable AI processing."
            )
        genai.configure(api_key=api_key)
        return genai.GenerativeModel(self.model_name)

    def run(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.2,
        max_tokens: int = 512,
    ) -> str:
        """Send a prompt to Gemini and return the generated text or raise an LLMError."""
        model = self._get_configured_model()
        full_prompt = f"{system_prompt}\n\n{prompt}" if system_prompt else prompt

        try:
            response = model.generate_content(
                full_prompt,
                generation_config=genai.types.GenerationConfig(
                    temperature=temperature,
                    max_output_tokens=max_tokens,
                ),
            )
        except Exception as exc:
            msg = str(exc)
            lowered = msg.lower()
            if "api_key" in lowered or "api key" in lowered or "permission" in lowered:
                raise LLMConfigurationError(f"Gemini authentication failed: {msg}") from exc
            raise LLMGenerationError(f"Gemini API request failed: {msg}") from exc

        if getattr(response, "candidates", None) and response.candidates[0].content.parts:
            text = (response.text or "").strip()
            if text:
                return text

        raise LLMGenerationError("No valid text returned from Gemini.")


