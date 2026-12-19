from __future__ import annotations
import threading
import time
import numpy as np

class AudioEngine:
    """Safe audio pass-through foundation. AI conversion plugs into process_audio()."""
    def __init__(self):
        self.stream = None
        self.running = False
        self.enabled = False
        self.input_device = None
        self.output_device = None
        self.sample_rate = 48000
        self.block_size = 256
        self.last_callback_ms = 0.0
        self.dropouts = 0
        self._lock = threading.RLock()

    @staticmethod
    def devices():
        import sounddevice as sd
        return sd.query_devices()

    def process_audio(self, audio: np.ndarray) -> np.ndarray:
        """Replace this with a vetted, compatible local AI inference adapter."""
        # The starter app deliberately passes audio through unchanged. It does not
        # claim to perform AI voice conversion until a real model adapter is installed.
        return audio

    def _callback(self, indata, outdata, frames, timing, status):
        started = time.perf_counter()
        if status:
            self.dropouts += 1
        try:
            audio = indata.copy()
            if self.enabled:
                audio = self.process_audio(audio)
            outdata[:] = audio
        except Exception:
            self.dropouts += 1
            outdata[:] = indata
        self.last_callback_ms = (time.perf_counter() - started) * 1000

    def start(self, input_device=None, output_device=None):
        import sounddevice as sd
        with self._lock:
            self.stop()
            self.input_device, self.output_device = input_device, output_device
            self.stream = sd.Stream(samplerate=self.sample_rate, blocksize=self.block_size,
                                    device=(input_device, output_device), channels=1,
                                    dtype="float32", callback=self._callback,
                                    latency="low")
            self.stream.start()
            self.running = True

    def stop(self):
        with self._lock:
            if self.stream is not None:
                try:
                    self.stream.stop()
                    self.stream.close()
                finally:
                    self.stream = None
            self.running = False
