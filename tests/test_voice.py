
import sys
from pathlib import Path

# Locate the main 47 project directory.
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Add it to Python's import search path.
sys.path.insert(0, str(PROJECT_ROOT))

from voice.listener import VoiceListener


def main():
    listener = VoiceListener()

    print("=" * 40)
    print("       47 VOICE TEST")
    print("=" * 40)

    print("\nSpeak a short sentence when prompted.")

    result = listener.listen()

    if result:
        print("\n[SUCCESS] Voice recognition is working!")
        print(f"Recognised: {result}")
    else:
        print("\n[NOTICE] No speech was recognised.")


if __name__ == "__main__":
    main()
