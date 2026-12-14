"""Natural voice: python tts.py out.wav "text"  (Kokoro, local, free)."""
import sys, os, soundfile as sf
from kokoro_onnx import Kokoro
H = os.path.dirname(os.path.abspath(__file__))
k = Kokoro(os.path.join(H, "kokoro-v1.0.onnx"), os.path.join(H, "voices-v1.0.bin"))
voice = os.environ.get("VOICE", "af_heart")
for i in range(1, len(sys.argv), 2):
    samples, sr = k.create(sys.argv[i + 1], voice=voice, speed=1.0, lang="en-us")
    sf.write(sys.argv[i], samples, sr)
