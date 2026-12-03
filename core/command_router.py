
class CommandRouter:
    def __init__(self, assistant):
        self.assistant = assistant

    def handle(self, user_input):
        command = user_input.strip().lower()

        if command == "help":
            return self.help()

        if command == "status":
            return self.status()

        if command == "clear":
            self.assistant.conversation_history.clear()
            return "Conversation history cleared."

        if command in ("exit", "quit", "shutdown"):
            return None

        # Ordinary messages go to the AI brain.
        return self.assistant.respond(user_input)

    @staticmethod
    def help():
        return """
47 COMMANDS

help     - Show available commands
status   - Check assistant connection
clear    - Clear current conversation
exit     - Shut down 47

You can also speak or type naturally.
"""

    def status(self):
        connection = self.assistant.ai.check_connection()

        if not connection["connected"]:
            return "Ollama is currently offline."

        if not connection["model_available"]:
            return "The configured AI model is unavailable."

        return (
            "47 is ONLINE.\n"
            f"AI Model: {self.assistant.ai.model}\n"
            "Connection: Healthy"
        )
