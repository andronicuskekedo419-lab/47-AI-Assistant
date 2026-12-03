"""Terminal interface for 47 (fallback if the desktop UI is unavailable)."""

from core.assistant import Assistant
from core.command_router import CommandRouter
from voice.listener import VoiceListener
from voice.speaker import VoiceSpeaker


def main():
    print("=" * 45)
    print("             47 AI ASSISTANT")
    print("=" * 45)

    assistant = Assistant()
    router = CommandRouter(assistant)
    connection = assistant.ai.check_connection()

    if not connection.get("connected"):
        print("\n[ERROR] Cannot connect to Gemini.")
        print(connection.get("error", "Unknown error"))
        return

    if not connection.get("model_available"):
        print("\n[ERROR] Configured Gemini model is unavailable.")
        return

    print("\n[ONLINE] Gemini API connection established.")
    print(f"[MODEL] {assistant.ai.model}")

    try:
        speaker = VoiceSpeaker()
    except Exception as error:
        print(f"\n[VOICE ERROR] {error}")
        speaker = None

    listener = VoiceListener()
    print("\n47: Hello. I'm online and ready.")
    print("\nT - Type a message")
    print("V - Continuous voice mode")
    print("Q - Quit")
    print("-" * 45)

    while True:
        try:
            mode = input("\nSELECT MODE (T/V/Q): ").strip().lower()

            if mode == "q":
                print("\n47: Shutting down. Goodbye.")
                break

            if mode == "t":
                user_input = input("\nYOU: ").strip()
            elif mode == "v":
                while True:
                    user_input = listener.listen_for_wake_word()
                    if user_input is None:
                        print("\n47: Returning to main menu.")
                        break
                    response = router.handle(user_input)
                    if response is None:
                        print("\n47: Shutting down. Goodbye.")
                        return
                    print(f"\n47: {response}")
                    if speaker:
                        speaker.speak(response)
            else:
                print("47: Please select T, V or Q.")
                continue

            if mode == "t" and user_input:
                response = router.handle(user_input)
                if response is None:
                    print("\n47: Shutting down. Goodbye.")
                    break
                print(f"\n47: {response}")
                if speaker:
                    speaker.speak(response)

        except KeyboardInterrupt:
            print("\n\n47: Shutting down.")
            break


if __name__ == "__main__":
    main()
