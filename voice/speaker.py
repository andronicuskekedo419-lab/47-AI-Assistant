
import wave
import tempfile
from pathlib import Path

import sounddevice as sd
from piper import PiperVoice

from config.settings import PIPER_MODEL_DIR


class VoiceSpeaker:
    def __init__(self):
        self.model_path = (
            PIPER_MODEL_DIR / "en_AU-librivox-medium.onnx"
        )

        self.config_path = Path(
            str(self.model_path) + ".json"
        )

        self.speaker_id = 5
        self.voice = None

        self.load_voice()

    def load_voice(self):
        if not self.model_path.exists():
            raise FileNotFoundError(
                f"Voice model not found: {self.model_path}"
            )

        if not self.config_path.exists():
            raise FileNotFoundError(
                f"Voice configuration not found: {self.config_path}"
            )

        print("47: Loading local voice...")

        self.voice = PiperVoice.load(
            self.model_path,
            config_path=self.config_path
        )

        print("47: Voice loaded successfully.")

    def speak(self, text):
        if not text or not text.strip():
            return False

        if self.voice is None:
            print("47: Voice engine is unavailable.")
            return False

        try:
            print("47: Generating speech...")

            with tempfile.NamedTemporaryFile(
                suffix=".wav",
                delete=False
            ) as temp_file:
                wav_path = Path(temp_file.name)

            try:
                with wave.open(str(wav_path), "wb") as wav_file:
                    self.voice.synthesize_wav(
                        text,
                        wav_file
                    )

                with wave.open(str(wav_path), "rb") as wav_file:
                    sample_rate = wav_file.getframerate()
                    channels = wav_file.getnchannels()
                    sample_width = wav_file.getsampwidth()
                    frames = wav_file.readframes(
                        wav_file.getnframes()
                    )

                import numpy as np

                if sample_width != 2:
                    raise ValueError(
                        f"Unsupported WAV sample width: {sample_width}"
                    )

                audio = np.frombuffer(
                    frames,
                    dtype=np.int16
                )

                if channels > 1:
                    audio = audio.reshape(-1, channels)

                print("47: Speaking...")

                sd.play(audio, samplerate=sample_rate)
                sd.wait()

                return True

            finally:
                wav_path.unlink(missing_ok=True)

        except Exception as error:
            print(f"47: Voice output error: {error}")
            return False
