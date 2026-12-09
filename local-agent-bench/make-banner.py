"""Banner graphic for local-agent-bench. Run: python make-banner.py -> banner.png"""
from PIL import Image, ImageDraw, ImageFont
import os

W, H = 1500, 500
BG = (12, 16, 24)
PANEL = (20, 27, 38)
EDGE = (48, 62, 84)
TITLE = (235, 240, 248)
SUB = (150, 165, 185)
GREEN = (84, 200, 130)
AMBER = (230, 170, 80)
ACCENT = (96, 165, 250)

img = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(img)


def font(size, bold=False):
    names = ["segoeui.ttf" if not bold else "segoeuib.ttf", "arial.ttf"]
    for n in names:
        p = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", n)
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


# Panel with border
d.rounded_rectangle([20, 20, W - 20, H - 20], radius=18, fill=PANEL, outline=EDGE, width=2)

d.text((60, 55), "local-agent-bench", font=font(56, True), fill=TITLE)
d.text((62, 125), "Small local models on real tasks. The harness gets measured.", font=font(24), fill=SUB)

# Task rows: name, status, repair count
rows = [
    ("todo-cli", "PASS", "1 harness repair", GREEN),
    ("port-scan", "PASS", "0 harness repairs", GREEN),
    ("doc-answer", "PASS", "0 harness repairs", GREEN),
]
y = 190
for name, status, note, color in rows:
    d.rounded_rectangle([60, y, W - 60, y + 62], radius=10, fill=BG, outline=EDGE, width=1)
    d.rectangle([60, y, 68, y + 62], fill=color)
    d.text((90, y + 16), name, font=font(26, True), fill=TITLE)
    d.text((420, y + 18), status, font=font(24, True), fill=color)
    d.text((560, y + 19), note, font=font(22), fill=SUB)
    y += 78

d.text((62, H - 58), "Any OpenAI-compatible endpoint: Ollama, llama.cpp, LM Studio, custom engines", font=font(20), fill=ACCENT)

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "banner.png")
img.save(out)
print(out)