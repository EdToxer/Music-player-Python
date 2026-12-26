"""Streaming stereo playback with a stateful, linear-phase FIR equalizer."""
import miniaudio as ma
import numpy as np

RATE = 44100
BANDS = (80, 250, 1000, 4000, 12000)
PRESETS = {
    "Flat": (0, 0, 0, 0, 0),
    "Bass boost": (6, 3, 0, 0, 0),
    "Vocals": (-3, -1, 3, 4, 1),
    "Bright": (-2, 0, 0, 3, 5),
    "Warm": (3, 2, 0, -1, -3),
}
TAPS = 1025


def kernel(gains):
    """Sample the requested response in dB, then window its impulse response."""
    if len(gains) != len(BANDS) or any(abs(g) > 12 for g in gains):
        raise ValueError("Expected five gains between -12 and 12 dB")
    if not any(gains):
        return None
    frequencies = np.fft.rfftfreq(TAPS, 1 / RATE)
    db = np.interp(np.log2(np.maximum(1, frequencies)), np.log2(BANDS), gains)
    impulse = np.fft.fftshift(np.fft.irfft(10 ** (db / 20), n=TAPS))
    return (impulse * np.hanning(TAPS)).astype(np.float32)


class Audio:
    def __init__(self, backends=None):
        self.backends = backends
        self.device = self.decoder = self.callback = None
        self.volume = 0.75
        self.filter = None
        self.frames = 0
        self.paused = self.finished = False
        self.history = np.zeros((TAPS - 1, 2), dtype=np.float32)

    @property
    def position(self):
        return self.frames * 1000 // RATE

    @property
    def playing(self):
        return self.decoder is not None and not self.paused and not self.finished

    def open(self):
        if self.device is None:
            self.device = ma.PlaybackDevice(output_format=ma.SampleFormat.FLOAT32,
                                            sample_rate=RATE, buffersize_msec=25,
                                            backends=self.backends, app_name="Music Player")
            if self.backends is None and self.device.backend.lower() == "null":
                self.close()
                raise ma.MiniaudioError("No audio device")

    def start(self, path, ms=0, paused=False):
        self.stop()
        self.frames = (ms * RATE + 999) // 1000
        self.decoder = ma.stream_file(str(path), output_format=ma.SampleFormat.FLOAT32,
                                      sample_rate=RATE, seek_frame=self.frames)
        self.paused = paused
        self.callback = self.stream()
        next(self.callback)
        self.device.start(self.callback)

    def process(self, samples):
        block = np.frombuffer(samples, dtype=np.float32).reshape(-1, 2)
        taps = self.filter
        if taps is not None:
            padded = np.concatenate((self.history, block))
            self.history[:] = padded[-len(self.history):]
            block = np.column_stack([np.convolve(channel, taps, "valid")
                                     for channel in padded.T])
        else:
            self.history.fill(0)
        return np.clip(block * self.volume, -1, 1).astype(np.float32, copy=False).tobytes()

    def stream(self):
        count = yield b""
        while True:
            output = b""
            if not self.paused and not self.finished:
                try:
                    samples = self.decoder.send(count)
                    output = self.process(samples)
                    self.frames += len(samples) // 2
                except (StopIteration, ma.MiniaudioError, OSError):
                    self.finished = True
            count = yield output.ljust(count * 8, b"\0")

    def stop(self):
        if self.device and self.device.running:
            self.device.stop()
        if self.decoder is not None:
            self.decoder.close()
        self.decoder = self.callback = None
        self.paused = self.finished = False
        self.frames = 0
        self.history.fill(0)

    def close(self):
        self.stop()
        if self.device:
            self.device.close()
            self.device = None
