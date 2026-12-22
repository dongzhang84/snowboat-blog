"""English narration for philosophy_of_math.mp4 (Kokoro-82M, voice am_michael, runs locally, Apache-2.0).
Writes audio/pm_line_XX.wav and prints each line's length. Start times are in philosophy_of_math_mix.sh.
Usage: SPEED=1.12 ~/.cache/kokoro/venv/bin/python philosophy_of_math_narration.py ~/.cache/kokoro [VOICE]"""
import os, sys
import soundfile as sf
from kokoro_onnx import Kokoro

LINES = [
    "Modern mathematics is a mountain of theorems.",
    "Reaching a frontier like condensed mathematics can take a decade.",
    "With AI, we can learn differently: first ask what structure each theory studies, and why.",
    "Months become days, and the frontier comes into view.",
    "Bourbaki saw mathematics as one edifice of structures.",
    "With AI, we can see it from above, and build what comes next.",
]
model_dir = sys.argv[1]
voice = sys.argv[2] if len(sys.argv) > 2 else "am_michael"
speed = float(os.environ.get("SPEED", "1.12"))
k = Kokoro(os.path.join(model_dir, "kokoro-v1.0.onnx"), os.path.join(model_dir, "voices-v1.0.bin"))
here = os.path.dirname(os.path.abspath(__file__)); os.makedirs(os.path.join(here, "audio"), exist_ok=True)
for i, text in enumerate(LINES):
    samples, sr = k.create(text, voice=voice, speed=speed, lang="en-us")
    sf.write(os.path.join(here, "audio", f"pm_line_{i:02d}.wav"), samples, sr)
    print(f"{i} {len(samples) / sr:5.2f} s  {text}")
