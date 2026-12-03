
import requests

from config.settings import (
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
    AI_TIMEOUT,
)


class OllamaClient:
    def __init__(self):
        self.base_url = OLLAMA_BASE_URL.rstrip("/")
        self.model = OLLAMA_MODEL

    def check_connection(self):
        """Check whether the local Ollama server is available."""
        try:
            response = requests.get(
                f"{self.base_url}/api/tags",
                timeout=10
            )
            response.raise_for_status()

            models = response.json().get("models", [])
            available_models = [
                model.get("name", "") for model in models
            ]

            return {
                "connected": True,
                "model_available": any(
                    name == self.model
                    or name.startswith(self.model + ":")
                    for name in available_models
                ),
                "models": available_models,
            }

        except requests.RequestException as error:
            return {
                "connected": False,
                "model_available": False,
                "error": str(error),
            }

    def chat(self, message, history=None):
        """Send a message to the local AI model."""
        messages = history or []

        messages.append({
            "role": "user",
            "content": message
        })

        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
        }

        try:
            response = requests.post(
                f"{self.base_url}/api/chat",
                json=payload,
                timeout=AI_TIMEOUT,
            )

            response.raise_for_status()
            result = response.json()

            return result["message"]["content"]

        except requests.RequestException as error:
            return f"AI connection error: {error}"

        except (KeyError, ValueError):
            return "AI returned an unexpected response."
