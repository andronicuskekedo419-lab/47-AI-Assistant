
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from voice.speaker import VoiceSpeaker


def main():
    speaker = VoiceSpeaker()

    print("=" * 40)
    print("       47 VOICE OUTPUT TEST")
    print("=" * 40)

    speaker.speak(
        "Hello. My name is 47. "
        "I'm online and ready to assist you. "
        "How are you doing today?"
    )

    print("\n[SUCCESS] Speaking test completed.")


if __name__ == "__main__":
    main()
