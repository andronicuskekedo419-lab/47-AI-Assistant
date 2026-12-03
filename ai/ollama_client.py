"""Local Ollama client used by 47.

This module deliberately keeps conversation history immutable from the
caller's point of view: each request gets its own message-list copy.
"""

from copy import deepcopy

import requests

from config.settings import (
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
    AI_TIMEOUT,
)


class OllamaClient:
    """Small, synchronous client for Ollama's local chat API."""

    def __init__(self):
        self.base_url = OLLAMA_BASE_URL.rstrip("/")
        self.model = OLLAMA_MODEL
        self.timeout = AI_TIMEOUT
        self.session = requests.Session()

    def check_connection(self):
        """Return Ollama availability and whether the configured model exists."""
        try:
            response = self.session.get(
                f"{self.base_url}/api/tags",
                timeout=10,
            )
            response.raise_for_status()

            payload = response.json()
            models = payload.get("models", [])
            available_models = [
                item.get("name", "")
                for item in models
                if isinstance(item, dict)
            ]

            model_available = any(
                name == self.model
                or name.split(":")[0] == self.model.split(":")[0]
                for name in available_models
            )

            return {
                "connected": True,
                "model_available": model_available,
                "models": available_models,
            }

        except requests.RequestException as error:
            return {
                "connected": False,
                "model_available": False,
                "models": [],
                "error": str(error),
            }
        except (ValueError, TypeError) as error:
            return {
                "connected": True,
                "model_available": False,
                "models": [],
                "error": f"Ollama returned invalid model information: {error}",
            }

    @staticmethod
    def _prepare_messages(message, history=None):
        """Build a private, validated message list without mutating history."""
        messages = []

        if history:
            for item in deepcopy(history):
                if not isinstance(item, dict):
                    continue

                role = item.get("role")
                content = item.get("content")

                if role not in {"system", "user", "assistant"}:
                    continue

                if not isinstance(content, str) or not content.strip():
                    continue

                messages.append({
                    "role": role,
                    "content": content,
                })

        messages.append({
            "role": "user",
            "content": message.strip(),
        })

        return messages

    def chat(self, message, history=None):
        """Send one message to Ollama and return the assistant's response."""
        if not isinstance(message, str) or not message.strip():
            return "Please enter a message before asking 47."

        messages = self._prepare_messages(message, history)

        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
        }

        try:
            response = self.session.post(
                f"{self.base_url}/api/chat",
                json=payload,
                timeout=self.timeout,
            )
            response.raise_for_status()

            result = response.json()
            answer = result.get("message", {}).get("content")

            if not isinstance(answer, str) or not answer.strip():
                return "Ollama returned an empty or unexpected response."

            return answer.strip()

        except requests.Timeout:
            return (
                "AI connection error: Ollama took too long to respond. "
                "Please try again."
            )
        except requests.ConnectionError:
            return (
                "AI connection error: I cannot reach Ollama. "
                "Check that Ollama is running on this computer."
            )
        except requests.HTTPError as error:
            details = ""
            if error.response is not None:
                details = error.response.text[:300].strip()

            if details:
                return f"AI connection error: Ollama returned an HTTP error. {details}"

            return f"AI connection error: {error}"
        except requests.RequestException as error:
            return f"AI connection error: {error}"
        except (ValueError, TypeError, AttributeError):
            return "Ollama returned an invalid response. Please try again."
