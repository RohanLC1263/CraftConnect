import math, wave, struct, os
out_dir = "data/demo_samples"
os.makedirs(out_dir, exist_ok=True)
path = os.path.join(out_dir, "sample_audio.wav")
framerate = 22050
duration = 1.0
frequency = 440.0
amplitude = 16000
nframes = int(framerate * duration)
with wave.open(path, 'w') as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(framerate)
    for i in range(nframes):
        t = i / framerate
        value = int(amplitude * math.sin(2 * math.pi * frequency * t))
        w.writeframes(struct.pack('<h', value))
print("WAV written to", path)
