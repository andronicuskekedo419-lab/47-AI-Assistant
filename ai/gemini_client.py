"""Gemini API client used by 47.

The API key is read from GEMINI_API_KEY in the local .env file.
Never print or log the key.
"""

from google import genai
from google.genai import types

from config.settings import GEMINI_API_KEY, GEMINI_MODEL, AI_TIMEOUT


class GeminiClient:
    """Synchronous Google Gemini client with a chat() interface."""

    def __init__(self):
        self.api_key = GEMINI_API_KEY
        self.model = GEMINI_MODEL
        self.timeout = AI_TIMEOUT
        self.client = None

        if self.api_key:
            self.client = genai.Client(
                api_key=self.api_key,
                http_options=types.HttpOptions(timeout=self.timeout * 1000),
            )

    def check_connection(self):
        """Check configuration and validate access to the selected model."""
        if not self.api_key:
            return {
                "connected": False,
                "model_available": False,
                "error": (
                    "GEMINI_API_KEY is missing. Add your Gemini API key "
                    "to the .env file in the 47 project folder."
                ),
            }

        try:
            self.client.models.get(model=self.model)
            return {
                "connected": True,
                "model_available": True,
                "model": self.model,
            }
        except Exception as error:
            message = str(error)
            if "API_KEY_INVALID" in message or "api key not valid" in message.lower():
                message = "Gemini rejected the API key. Check GEMINI_API_KEY in .env."
            return {
                "connected": False,
                "model_available": False,
                "error": f"Gemini connection failed: {message[:400]}",
            }

    @staticmethod
    def _prepare_history(history):
        contents = []
        system_instruction = None

        if not isinstance(history, list):
            return contents, system_instruction

        for item in history:
            if not isinstance(item, dict):
                continue

            role = item.get("role")
            content = item.get("content")

            if not isinstance(content, str) or not content.strip():
                continue

            if role == "system":
                system_instruction = content.strip()
                continue

            if role == "assistant":
                role = "model"
            elif role != "user":
                continue

            contents.append(
                types.Content(
                    role=role,
                    parts=[types.Part.from_text(text=content.strip())],
                )
            )

        return contents, system_instruction

    def chat(self, message, history=None):
        """Send a message and return Gemini's text response."""
        if not isinstance(message, str) or not message.strip():
            return "Please enter a message before asking 47."

        if not self.client:
            return (
                "AI connection error: GEMINI_API_KEY is missing. "
                "Add your Gemini API key to the project's .env file."
            )

        contents, system_instruction = self._prepare_history(history)
        contents.append(
            types.Content(
                role="user",
                parts=[types.Part.from_text(text=message.strip())],
            )
        )

        try:
            response = self.client.models.generate_content(
                model=self.model,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=0.7,
                ),
            )
            answer = response.text

            if not isinstance(answer, str) or not answer.strip():
                return "Gemini returned an empty response. Please try again."

            return answer.strip()

        except Exception as error:
            message = str(error)
            if "API_KEY_INVALID" in message or "api key not valid" in message.lower():
                detail = "Gemini rejected the API key. Check GEMINI_API_KEY in .env."
            elif "429" in message or "RESOURCE_EXHAUSTED" in message:
                detail = "Gemini API quota or rate limit reached. Check your Google AI Studio usage."
            elif "404" in message or "NOT_FOUND" in message:
                detail = f"Gemini model '{self.model}' was not found or is unavailable for this API key."
            else:
                detail = message[:400]

            return f"AI connection error: {detail}"
