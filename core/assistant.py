import json

from ai.gemini_client import GeminiClient
from memory.long_term_memory import LongTermMemory


class Assistant:
    def __init__(self):
        self.name = "47"
        self.ai = GeminiClient()
        self.memory = LongTermMemory()

        self.conversation_history = []
        self.pending_memory = None
        self.pending_action = None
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
- Never claim to access the computer, microphone, camera or screen
  unless an authorised tool is connected.
- Ask for confirmation before consequential actions.
- Never send messages, delete files or make purchases without explicit approval.
"""

    def register_action(self, name, handler, description="", requires_approval=True):
        name = name.strip().lower()
        if not name:
            raise ValueError("Action name cannot be empty.")
        if not callable(handler):
            raise TypeError("Action handler must be callable.")
        self.actions[name] = {
            "handler": handler,
            "description": description,
            "requires_approval": requires_approval,
        }
        return True

    def list_actions(self):
        return [
            {
                "name": name,
                "description": action["description"],
                "requires_approval": action["requires_approval"],
            }
            for name, action in self.actions.items()
        ]

    def request_action(self, name, payload=None):
        name = name.strip().lower()
        action = self.actions.get(name)
        if action is None:
            return f"I don't have an action registered called '{name}'."
        if self.pending_action or self.pending_memory:
            return "Another approval is already pending. Please resolve it first."
        if action["requires_approval"]:
            self.pending_action = {"name": name, "payload": payload}
            return (
                f"I am ready to perform: {name}.\n{action['description']}\n"
                "Do you approve? Say yes to proceed or no to cancel."
            )
        return self._execute_action(name, payload)

    def _execute_action(self, name, payload=None):
        action = self.actions.get(name)
        if action is None:
            return "That action is no longer available."
        try:
            result = action["handler"](payload)
            return "The action completed." if result is None else str(result)
        except Exception as error:
            print(f"47 Action Error [{name}]: {error}")
            return f"I couldn't complete that action: {error}"

    def handle_action_approval(self, message):
        if not self.pending_action:
            return None
        answer = message.strip().lower()
        approvals = {"yes", "yes proceed", "approve", "approved", "confirm", "confirmed", "go ahead", "do it"}
        rejections = {"no", "no cancel", "cancel", "reject", "rejected", "don't", "do not", "stop"}
        if answer in approvals:
            pending = self.pending_action
            self.pending_action = None
            return self._execute_action(pending["name"], pending["payload"])
        if answer in rejections:
            self.pending_action = None
            return "Action cancelled. Nothing was executed."
        return "I am waiting for your approval. Say yes to proceed or no to cancel."

    def get_memory_context(self):
        memories = self.memory.recall(limit=15)
        if not memories:
            return "No saved memories are currently available."
        return "\n".join(
            f"- [{item['category']}] {item['content']}" for item in memories
        )

    def remember(self, content, category="general"):
        return self.memory.remember(content, category)

    def recall_memories(self, query=None):
        return self.memory.recall(query=query)

    def handle_memory_approval(self, message):
        if not self.pending_memory:
            return None
        answer = message.strip().lower()
        approvals = {"yes", "yes remember", "save it", "save that", "confirm", "approved"}
        rejections = {"no", "don't", "do not", "cancel", "don't save it", "do not save it", "reject"}
        if answer in approvals:
            content = self.pending_memory["content"]
            category = self.pending_memory["category"]
            success = self.memory.remember(content, category)
            self.pending_memory = None
            return "I've saved that in my local memory." if success else "I couldn't save that information."
        if answer in rejections:
            self.pending_memory = None
            return "Understood. I won't save that information."
        return "Please say yes to save it, or no to cancel the memory suggestion."

    def suggest_memory(self, content, category="general"):
        if self.pending_memory:
            return "You already have a pending memory suggestion. Please approve or reject it first."
        if not content.strip():
            return "There is no information to save."
        self.pending_memory = {"content": content.strip(), "category": category}
        return (
            "Would you like me to remember this for future conversations? "
            f"'{content.strip()}' Say yes to save it or no to cancel."
        )

    def detect_memory_candidate(self, user_message):
        detector_prompt = """
You are the memory detection component of assistant 47.
Identify whether the user's latest message contains a useful, stable fact
that could improve future conversations.

Allowed categories: personal, education, career, goals, interests, preferences, projects.
Do not suggest ordinary questions, temporary feelings, secrets, passwords,
API keys, access tokens, sensitive personal information, guesses or assumptions.
Only identify information clearly stated by the user.

Return ONLY valid JSON:
{"should_remember": true, "category": "education", "content": "The user is studying IT."}
If unsuitable, return:
{"should_remember": false, "category": "general", "content": ""}
"""
        try:
            result = self.ai.chat(
                user_message,
                history=[{"role": "system", "content": detector_prompt}],
            ).strip()
            if result.startswith("```"):
                result = result.replace("```json", "").replace("```", "").strip()
            start, end = result.find("{"), result.rfind("}")
            if start == -1 or end == -1:
                return None
            data = json.loads(result[start:end + 1])
            allowed = {"personal", "education", "career", "goals", "interests", "preferences", "projects"}
            if data.get("should_remember") is not True or data.get("category") not in allowed:
                return None
            content = data.get("content")
            if not isinstance(content, str) or not content.strip() or len(content) > 500:
                return None
            return {"category": data["category"], "content": content.strip()}
        except Exception as error:
            print(f"47 Memory Detection Error: {error}")
            return None

    def retrieve_relevant_memories(self, message):
        memories = self.recall_memories()
        if not memories:
            return "I don't have any saved memories yet."

        question = message.lower().strip()
        category_keywords = {
            "personal": ("personal", "my name", "who am i"),
            "education": ("education", "study", "studies", "school", "college", "tafe", "course", "qualification"),
            "career": ("career", "job", "work", "profession", "employment"),
            "goals": ("goal", "goals", "ambition", "future", "target"),
            "interests": ("interest", "interests", "hobby", "hobbies"),
            "preferences": ("preference", "preferences", "favourite", "favorite", "prefer", "like"),
            "projects": ("project", "projects", "building", "developing"),
        }
        selected_category = None
        for category, keywords in category_keywords.items():
            if any(keyword in question for keyword in keywords):
                selected_category = category
                break

        general_phrases = {
            "what do you remember about me", "what do you know about me",
            "show my memories", "what have you remembered", "what do you remember",
        }
        is_general = question.rstrip("?.!") in general_phrases

        if selected_category and not is_general:
            selected = []
            for item in memories:
                content = item["content"].lower()
                if item["category"] == selected_category:
                    selected.append(item)
                elif selected_category == "preferences" and any(
                    word in content for word in ("favourite", "favorite", "prefer", "like", "dislike")
                ):
                    selected.append(item)
            memories = selected

        if not memories:
            return f"I don't currently have any saved memories about your {selected_category}."

        heading = (
            f"Here is what I remember about your {selected_category}:"
            if selected_category and not is_general
            else "Here is what I currently remember:"
        )
        return "\n".join([heading] + [f"- {item['content']}" for item in memories])

    def respond(self, user_message):
        if not user_message or not user_message.strip():
            return "I'm listening. What would you like me to do?"

        cleaned = user_message.strip()
        lower = cleaned.lower()

        if self.pending_action:
            return self.handle_action_approval(cleaned)
        if self.pending_memory:
            approval = self.handle_memory_approval(cleaned)
            if approval:
                return approval

        for phrase in ("remember that ", "remember: ", "save this: ", "save that "):
            if lower.startswith(phrase):
                content = cleaned[len(phrase):].strip()
                return self.suggest_memory(content) if content else "What would you like me to remember?"

        if lower.startswith("suggest memory:"):
            return self.suggest_memory(cleaned[len("suggest memory:"):].strip())

        recall_phrases = (
            "what do you remember", "show my memories", "what have you remembered",
            "what do you know about me", "what are my interests", "what are my goals",
            "what are my career goals", "what is my education", "what are my preferences",
            "what are my projects", "what is my favourite", "what is my favorite",
        )
        category_question = any(
            phrase in lower for phrase in (
                "my education", "my studies", "my career", "my goals", "my interests",
                "my hobbies", "my preferences", "my projects", "my favourite", "my favorite",
            )
        )
        if any(phrase in lower for phrase in recall_phrases) or category_question:
            return self.retrieve_relevant_memories(cleaned)

        memory_context = self.get_memory_context()
        system_prompt = self.system_prompt + "\n\nSAVED PERSONAL MEMORIES:\n" + memory_context
        messages = [{"role": "system", "content": system_prompt}]
        messages.extend(self.conversation_history)

        try:
            answer = self.ai.chat(cleaned, history=messages)
            if answer.startswith("AI connection error:"):
                return answer

            self.conversation_history.extend([
                {"role": "user", "content": cleaned},
                {"role": "assistant", "content": answer},
            ])
            self.conversation_history = self.conversation_history[-20:]

            candidate = self.detect_memory_candidate(cleaned)
            if candidate:
                return answer + "\n\n" + self.suggest_memory(
                    candidate["content"], candidate["category"]
                )
            return answer
        except Exception as error:
            return f"Something went wrong: {error}"
