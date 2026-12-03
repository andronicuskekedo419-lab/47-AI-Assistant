
import time
import re
from collections import deque

import numpy as np
import sounddevice as sd
import speech_recognition as sr


class VoiceListener:
    def __init__(self, device_index=1):
        self.device_index = device_index
        self.recognizer = sr.Recognizer()

        self.sample_rate = 16000
        self.chunk_duration = 0.1
        self.chunk_size = int(
            self.sample_rate * self.chunk_duration
        )

        self.energy_threshold = 450
        self.silence_duration = 1.2
        self.wait_timeout = 10
        self.max_duration = 15

        self.wake_words = (
            "hey 47",
            "hey forty seven",
            "hey 4 7",
            "hey for seven",
            "hello 47",
            "hello forty seven",
            "hello 4 7",
            "a 47",
            "a47",
        )

    def listen(self):
        print("\n47: Listening... Speak now.")

        audio_chunks = []
        pre_roll = deque(maxlen=4)

        speech_started = False
        silence_started = None
        recording_started = None
        wait_started = time.monotonic()

        try:
            with sd.InputStream(
                samplerate=self.sample_rate,
                channels=1,
                dtype="int16",
                blocksize=self.chunk_size,
                device=self.device_index
            ) as stream:

                while True:
                    data, overflowed = stream.read(
                        self.chunk_size
                    )

                    samples = data.flatten()

                    volume = np.sqrt(
                        np.mean(
                            samples.astype(np.float32) ** 2
                        )
                    )

                    now = time.monotonic()

                    if not speech_started:
                        pre_roll.append(samples.copy())

                        if volume >= self.energy_threshold:
                            speech_started = True
                            recording_started = now

                            audio_chunks.extend(
                                list(pre_roll)
                            )

                            print("47: Speech detected...")

                        elif now - wait_started >= self.wait_timeout:
                            print("47: No speech detected.")
                            return None

                    else:
                        audio_chunks.append(samples.copy())

                        if volume < self.energy_threshold:
                            if silence_started is None:
                                silence_started = now

                            elif (
                                now - silence_started
                                >= self.silence_duration
                            ):
                                break
                        else:
                            silence_started = None

                        if (
                            now - recording_started
                            >= self.max_duration
                        ):
                            break

            if not audio_chunks:
                return None

            audio_data = np.concatenate(audio_chunks)

            audio = sr.AudioData(
                audio_data.tobytes(),
                self.sample_rate,
                2
            )

            print("47: Processing speech...")

            text = self.recognizer.recognize_google(
                audio,
                language="en-AU"
            )

            print(f"YOU SAID: {text}")

            return text

        except sr.UnknownValueError:
            print("47: I couldn't understand that.")
            return None

        except sr.RequestError as error:
            print(f"47: Speech recognition error: {error}")
            return None

        except Exception as error:
            print(f"47: Microphone error: {error}")
            return None

    @staticmethod
    def normalize_text(text):
        text = text.lower().strip()
        text = re.sub(r"[^\w\s]", "", text)

        replacements = {
            "forty seven": "47",
            "forty-seven": "47",
            "four seven": "47",
            "for seven": "47",
            "fourty seven": "47",
        }

        for old, new in replacements.items():
            text = text.replace(old, new)

        return re.sub(r"\s+", " ", text).strip()

    def listen_for_wake_word(self):
        print(
            "\n47: Standing by. Say 'Hey 47' to wake me."
        )
        print(
            "47: Say 'stop listening' to disable voice standby."
        )

        while True:
            text = self.listen()

            if not text:
                continue

            command = self.normalize_text(text)

            if "stop listening" in command:
                print("47: Voice standby disabled.")
                return None

            # Detect the wake phrase and extract any
            # command spoken immediately after it.
            wake_patterns = (
                r"\bhey\s*47\b",
                r"\bhello\s*47\b",
                r"\ba\s*47\b",
            )

            for pattern in wake_patterns:
                match = re.search(pattern, command)

                if match:
                    command_text = command[
                        match.end():
                    ].strip()

                    if command_text:
                        return command_text

                    print(
                        "47: Yes? I'm listening."
                    )

                    return self.listen()

            # Also recognise a standalone "A47"
            # as a possible wake phrase.
            if command in ("a47", "a 47"):
                print(
                    "47: Yes? I'm listening."
                )
                return self.listen()
