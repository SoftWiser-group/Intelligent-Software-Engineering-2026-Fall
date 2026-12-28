"""Draw the ranch product icons used by the existing farm item cards."""
from pathlib import Path
from PIL import Image, ImageDraw

out = Path(__file__).resolve().parents[1] / "Assets/_Game/Resources/Interface"
scale = 3


def draw_icon(name, paint):
    image = Image.new("RGBA", (96 * scale, 96 * scale))
    paint(ImageDraw.Draw(image))
    image.resize((96, 96), Image.Resampling.LANCZOS).save(out / (name + ".png"), optimize=True)


def box(x, y, a, b):
    return (x * scale, y * scale, a * scale, b * scale)


def egg(draw):
    draw.ellipse(box(21, 73, 78, 84), fill="#6f4e3f45")
    draw.ellipse(box(21, 13, 74, 82), fill="#f0d5a3", outline="#8c6554", width=4 * scale)
    draw.ellipse(box(28, 18, 63, 66), fill="#faecc9")
    draw.arc(box(34, 23, 59, 58), 158, 255, fill="#fff8df", width=5 * scale)
    for x, y in ((57, 63), (62, 52), (34, 68), (52, 71)):
        draw.ellipse(box(x, y, x + 3, y + 3), fill="#c5966e")


def steamed_egg(draw):
    draw.ellipse(box(14, 72, 82, 84), fill="#5f443344")
    draw.rounded_rectangle(box(14, 45, 83, 76), radius=13 * scale, fill="#5e8e88", outline="#4f6360", width=3 * scale)
    draw.ellipse(box(9, 30, 88, 59), fill="#fff0d9", outline="#806e58", width=3 * scale)
    draw.ellipse(box(17, 36, 80, 54), fill="#f1c86f")
    draw.rounded_rectangle(box(38, 41, 48, 45), radius=scale, fill="#fff4ce")
    draw.rounded_rectangle(box(51, 43, 62, 47), radius=scale, fill="#fff4ce")
    draw.line(box(38, 41, 62, 47), fill="#6b8b56", width=2 * scale)
    for x in (37, 57):
        draw.arc(box(x-10, 12, x+10, 29), 43, 206, fill="#bf9781", width=2 * scale)


if __name__ == "__main__":
    draw_icon("egg", egg)
    draw_icon("steamed_egg", steamed_egg)
