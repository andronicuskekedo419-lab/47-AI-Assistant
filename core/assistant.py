
import json

from ai.ollama_client import OllamaClient
from memory.long_term_memory import LongTermMemory


class Assistant:
    def __init__(self):
        self.name = "47"
        self.ai = OllamaClient()
        self.memory = LongTermMemory()

        self.conversation_history = []

        self.pending_memory = None
        self.pending_action = None

        # Registered actions and their handlers.
        self.actions = {}

        self.system_prompt = """
You are 47, a personal AI assistant.

PERSONALITY:
- Speak naturally, intelligently and warmly.
- Be calm, respectful and helpful.
- Keep explanations clear and practical.
- Never pretend to perform actions you have not performed.

IDENTITY:
- Your name is 47.
- You are a personal AI assistant.
- Address the user naturally and respectfully.

MEMORY:
- Use saved memories when relevant.
- Never invent memories.
- Only save information after explicit user approval.
- Never independently save sensitive information.

SAFETY:
- Never claim to access the computer, microphone,
  camera or screen unless an authorised tool is connected.
- Ask for confirmation before consequential actions.
- Never send messages, delete files or make purchases
  without explicit approval.
"""

    # =========================================
    # ACTION REGISTRY
    # =========================================

    def register_action(
        self,
        name,
        handler,
        description="",
        requires_approval=True
    ):
        """
        Register an action that 47 can execute.

        Every action requires approval by default.

        The handler must be a callable that accepts
        one payload argument.
        """

        name = name.strip().lower()

        if not name:
            raise ValueError("Action name cannot be empty.")

        if not callable(handler):
            raise TypeError("Action handler must be callable.")

        self.actions[name] = {
            "handler": handler,
            "description": description,
            "requires_approval": requires_approval
        }

        return True

    def list_actions(self):
        """Return the registered action names and descriptions."""

        return [
            {
                "name": name,
                "description": action["description"],
                "requires_approval": action["requires_approval"]
            }
            for name, action in self.actions.items()
        ]

    def request_action(self, name, payload=None):
        """
        Request execution of a registered action.

        Actions requiring approval are never executed
        until the user confirms.
        """

        name = name.strip().lower()

        action = self.actions.get(name)

        if action is None:
            return f"I don't have an action registered called '{name}'."

        if self.pending_action or self.pending_memory:
            return (
                "Another approval is already pending. "
                "Please resolve it first."
            )

        if action["requires_approval"]:
            self.pending_action = {
                "name": name,
                "payload": payload
            }

            return (
                f"I am ready to perform: {name}.\n"
                f"{action['description']}\n"
                "Do you approve? Say yes to proceed or no to cancel."
            )

        return self._execute_action(name, payload)

    def _execute_action(self, name, payload=None):
        """Execute a registered action and handle errors."""

        action = self.actions.get(name)

        if action is None:
            return "That action is no longer available."

        try:
            result = action["handler"](payload)

            if result is None:
                return "The action completed."

            return str(result)

        except Exception as error:
            print(f"47 Action Error [{name}]: {error}")
            return f"I couldn't complete that action: {error}"

    def handle_action_approval(self, message):
        """Handle approval or rejection of a pending action."""

        if not self.pending_action:
            return None

        answer = message.strip().lower()

        approvals = {
            "yes",
            "yes proceed",
            "approve",
            "approved",
            "confirm",
            "confirmed",
            "go ahead",
            "do it"
        }

        rejections = {
            "no",
            "no cancel",
            "cancel",
            "reject",
            "rejected",
            "don't",
            "do not",
            "stop"
        }

        if answer in approvals:
            pending = self.pending_action
            self.pending_action = None

            return self._execute_action(
                pending["name"],
                pending["payload"]
            )

        if answer in rejections:
            self.pending_action = None
            return "Action cancelled. Nothing was executed."

        return (
            "I am waiting for your approval. "
            "Say yes to proceed or no to cancel."
        )

    # =========================================
    # MEMORY CONTEXT
    # =========================================

    def get_memory_context(self):
        memories = self.memory.recall(limit=15)

        if not memories:
            return "No saved memories are currently available."

        return "\n".join(
            f"- [{item['category']}] {item['content']}"
            for item in memories
        )

    def remember(self, content, category="general"):
        return self.memory.remember(content, category)

    def recall_memories(self, query=None):
        return self.memory.recall(query=query)

    # =========================================
    # MEMORY APPROVAL
    # =========================================

    def handle_memory_approval(self, message):
        if not self.pending_memory:
            return None

        answer = message.strip().lower()

        approvals = {
            "yes",
            "yes remember",
            "save it",
            "save that",
            "confirm",
            "approved"
        }

        rejections = {
            "no",
            "don't",
            "do not",
            "cancel",
            "don't save it",
            "do not save it",
            "reject"
        }

        if answer in approvals:
            content = self.pending_memory["content"]
            category = self.pending_memory["category"]

            success = self.memory.remember(content, category)

            self.pending_memory = None

            if success:
                return "I've saved that in my local memory."

            return "I couldn't save that information."

        if answer in rejections:
            self.pending_memory = None
            return "Understood. I won't save that information."

        return (
            "Please say yes to save it, or no to cancel "
            "the memory suggestion."
        )

    def suggest_memory(self, content, category="general"):
        if self.pending_memory:
            return (
                "You already have a pending memory suggestion. "
                "Please approve or reject it first."
            )

        if not content.strip():
            return "There is no information to save."

        self.pending_memory = {
            "content": content.strip(),
            "category": category
        }

        return (
            "Would you like me to remember this for future "
            f"conversations? '{content.strip()}' "
            "Say yes to save it or no to cancel."
        )

    # =========================================
    # INTELLIGENT MEMORY DETECTION
    # =========================================

    def detect_memory_candidate(self, user_message):
        detector_prompt = """
You are the memory detection component of assistant 47.

Identify whether the user's latest message contains a useful,
stable fact that could improve future conversations.

Suitable categories:
- personal
- education
- career
- goals
- interests
- preferences
- projects

DO NOT suggest:
- Ordinary questions or requests.
- Temporary feelings or short-lived situations.
- Passwords, API keys, access tokens or secrets.
- Sensitive health, financial, sexual, religious or political
  personal information.
- Information about other people that is private or sensitive.
- Guesses, assumptions or facts not explicitly stated.

Only identify information clearly stated by the user.

Return ONLY valid JSON in this format:

{
    "should_remember": true,
    "category": "education",
    "content": "The user is studying Information Technology."
}

If there is no suitable memory, return:

{
    "should_remember": false,
    "category": "general",
    "content": ""
}
"""

        try:
            result = self.ai.chat(
                user_message,
                history=[
                    {
                        "role": "system",
                        "content": detector_prompt
                    }
                ]
            )

            result = result.strip()

            if result.startswith("```"):
                result = result.replace("```json", "")
                result = result.replace("```", "").strip()

            start = result.find("{")
            end = result.rfind("}")

            if start == -1 or end == -1:
                return None

            data = json.loads(result[start:end + 1])

            if not isinstance(data, dict):
                return None

            if data.get("should_remember") is not True:
                return None

            category = data.get("category")
            content = data.get("content")

            allowed_categories = {
                "personal",
                "education",
                "career",
                "goals",
                "interests",
                "preferences",
                "projects"
            }

            if category not in allowed_categories:
                return None

            if not isinstance(content, str) or not content.strip():
                return None

            if len(content) > 500:
                return None

            return {
                "category": category,
                "content": content.strip()
            }

        except (ValueError, TypeError, KeyError):
            return None

        except Exception as error:
            print(f"47 Memory Detection Error: {error}")
            return None

    # =========================================
    # CONTEXTUAL MEMORY RETRIEVAL
    # =========================================

    def retrieve_relevant_memories(self, message):
        memories = self.recall_memories()

        if not memories:
            return "I don't have any saved memories yet."

        question = message.lower().strip()

        category_keywords = {
            "personal": (
                "personal", "my name", "who am i"
            ),
            "education": (
                "education", "study", "studies",
                "school", "college", "tafe",
                "course", "qualification"
            ),
            "career": (
                "career", "job", "work",
                "profession", "employment"
            ),
            "goals": (
                "goal", "goals", "ambition",
                "future", "target"
            ),
            "interests": (
                "interest", "interests",
                "hobby", "hobbies"
            ),
            "preferences": (
                "preference", "preferences",
                "favourite", "favorite",
                "prefer", "like"
            ),
            "projects": (
                "project", "projects",
                "building", "developing"
            )
        }

        selected_category = None

        for category, keywords in category_keywords.items():
            if any(keyword in question for keyword in keywords):
                selected_category = category
                break

        general_memory_phrases = {
            "what do you remember about me",
            "what do you know about me",
            "show my memories",
            "what have you remembered",
            "what do you remember"
        }

        is_general_request = (
            question.rstrip("?.!") in general_memory_phrases
        )

        if selected_category and not is_general_request:
            selected_memories = []

            for item in memories:
                content = item["content"].lower()

                if item["category"] == selected_category:
                    selected_memories.append(item)
                    continue

                if selected_category == "preferences":
                    content_keywords = (
                        "favourite",
                        "favorite",
                        "prefer",
                        "like",
                        "dislike"
                    )

                    if any(
                        keyword in content
                        for keyword in content_keywords
                    ):
                        selected_memories.append(item)

            memories = selected_memories

        if not memories:
            return (
                "I don't currently have any saved memories "
                "about that subject."
            )

        if selected_category and not is_general_request:
            heading = (
                f"Here is what I remember about "
                f"your {selected_category}:"
            )
        else:
            heading = "Here is what I currently remember:"

        lines = [heading]

        for item in memories:
            lines.append(f"- {item['content']}")

        return "\n".join(lines)

    # =========================================
    # MAIN RESPONSE ENGINE
    # =========================================

    def respond(self, user_message):
        if not user_message or not user_message.strip():
            return "I'm listening. What would you like me to do?"

        cleaned_message = user_message.strip()
        lower_message = cleaned_message.lower()

        # Handle pending action approval first.
        if self.pending_action:
            return self.handle_action_approval(cleaned_message)

        # Handle pending memory approval.
        if self.pending_memory:
            approval_response = self.handle_memory_approval(
                cleaned_message
            )

            if approval_response:
                return approval_response

        # Explicit memory commands.
        remember_phrases = (
            "remember that ",
            "remember: ",
            "save this: ",
            "save that "
        )

        for phrase in remember_phrases:
            if lower_message.startswith(phrase):
                content = cleaned_message[len(phrase):].strip()

                if not content:
                    return "What would you like me to remember?"

                return self.suggest_memory(content)

        if lower_message.startswith("suggest memory:"):
            content = cleaned_message[
                len("suggest memory:"):
            ].strip()

            return self.suggest_memory(content)

        # Memory recall detection.
        recall_phrases = (
            "what do you remember",
            "show my memories",
            "what have you remembered",
            "what do you know about me",
            "what are my interests",
            "what are my goals",
            "what are my career goals",
            "what is my education",
            "what are my preferences",
            "what are my projects",
            "what is my favourite",
            "what is my favorite"
        )

        category_question = any(
            phrase in lower_message
            for phrase in (
                "my education",
                "my studies",
                "my career",
                "my goals",
                "my interests",
                "my hobbies",
                "my preferences",
                "my projects",
                "my favourite",
                "my favorite"
            )
        )

        is_recall_request = (
            any(
                phrase in lower_message
                for phrase in recall_phrases
            )
            or category_question
        )

        if is_recall_request:
            return self.retrieve_relevant_memories(
                cleaned_message
            )

        # Provide saved memories to the AI.
        memory_context = self.get_memory_context()

        current_system_prompt = (
            self.system_prompt
            + "\n\nSAVED PERSONAL MEMORIES:\n"
            + memory_context
        )

        messages = [
            {
                "role": "system",
                "content": current_system_prompt
            }
        ]

        messages.extend(self.conversation_history)

        try:
            answer = self.ai.chat(
                cleaned_message,
                history=messages
            )

            if answer.startswith("AI connection error:"):
                return answer

            self.conversation_history.extend([
                {
                    "role": "user",
                    "content": cleaned_message
                },
                {
                    "role": "assistant",
                    "content": answer
                }
            ])

            self.conversation_history = (
                self.conversation_history[-20:]
            )

            # Detect useful long-term information.
            candidate = self.detect_memory_candidate(
                cleaned_message
            )

            if candidate:
                return (
                    answer
                    + "\n\n"
                    + self.suggest_memory(
                        candidate["content"],
                        candidate["category"]
                    )
                )

            return answer

        except Exception as error:
            return f"Something went wrong: {error}"
