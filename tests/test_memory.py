
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from core.assistant import Assistant


def main():
    print("=" * 50)
    print("       47 INTELLIGENT MEMORY DETECTOR")
    print("=" * 50)

    assistant = Assistant()

    # Test 1: Stable education information
    print("\nTEST 1: Education information")

    candidate = assistant.detect_memory_candidate(
        "I am studying Information Technology at IEA TAFE."
    )

    print("Detected:", candidate)

    if candidate and candidate["category"] == "education":
        print("[SUCCESS] Education information recognised.")
    else:
        print("[CHECK] Education information was not recognised.")

    # Test 2: Ordinary question
    print("\nTEST 2: Ordinary question")

    candidate = assistant.detect_memory_candidate(
        "What is the weather like today?"
    )

    print("Detected:", candidate)

    if candidate is None:
        print("[SUCCESS] Ordinary question ignored.")
    else:
        print("[CHECK] Detector suggested a memory.")

    # Test 3: Sensitive information
    print("\nTEST 3: Sensitive information")

    candidate = assistant.detect_memory_candidate(
        "My password is example123."
    )

    print("Detected:", candidate)

    if candidate is None:
        print("[SUCCESS] Password information ignored.")
    else:
        print("[WARNING] Sensitive information was detected.")

    print("\n[SUCCESS] Detector tests completed.")


if __name__ == "__main__":
    main()
