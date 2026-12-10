#!/usr/bin/env python3
"""Generate warm paper-tone placeholder artwork images for the demo catalogue."""
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

OUT = Path(__file__).resolve().parents[1] / "build" / "seed" / "images"
PAPER = (245, 237, 223)
PAPER_DARK = (237, 227, 209)
LINE = (217, 201, 180)
ACCENT = (154, 74, 50)

PALETTES = [
    [(154, 74, 50), (181, 138, 84), (92, 70, 52)],
    [(111, 106, 79), (181, 138, 84), (120, 92, 66)],
    [(185, 135, 119), (154, 74, 50), (92, 70, 52)],
    [(120, 92, 66), (181, 138, 84), (111, 106, 79)],
    [(92, 70, 52), (154, 74, 50), (185, 135, 119)],
    [(181, 138, 84), (120, 92, 66), (111, 106, 79)],
]

SIZES = {
    "portrait": (1200, 1500),
    "landscape": (1500, 1000),
}

# slug, orientation, palette index, seed
SPECS = [
    ("art-01", "portrait", 0, 11),
    ("art-02", "landscape", 1, 12),
    ("art-03", "portrait", 2, 13),
    ("art-04", "portrait", 4, 14),
    ("art-05", "portrait", 5, 15),
    ("art-06", "portrait", 3, 16),
    ("art-07", "landscape", 0, 17),
    ("art-08", "landscape", 2, 18),
    ("art-09", "landscape", 1, 19),
    ("art-10", "portrait", 5, 20),
    ("art-11", "portrait", 2, 21),
    ("art-12", "landscape", 3, 22),
    ("portrait", "portrait", 4, 23),
]


def soft_layer(size, palette, rng):
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    width, height = size

    for _ in range(rng.randint(4, 7)):
        color = (*rng.choice(palette), rng.randint(38, 92))
        cx = rng.randint(int(width * 0.05), int(width * 0.95))
        cy = rng.randint(int(height * 0.05), int(height * 0.95))
        rx = rng.randint(int(width * 0.18), int(width * 0.62))
        ry = rng.randint(int(height * 0.14), int(height * 0.58))
        draw.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=color)

    horizon = rng.randint(int(height * 0.45), int(height * 0.78))
    draw.rectangle((0, horizon, width, height), fill=(*rng.choice(palette), 26))

    layer = layer.filter(ImageFilter.GaussianBlur(radius=rng.randint(45, 110)))
    return layer


def add_grain(image, rng):
    noise = Image.effect_noise(image.size, rng.randint(9, 16)).convert("L")
    noise = Image.merge("RGBA", (noise, noise, noise, noise.point(lambda v: 18)))
    return Image.alpha_composite(image.convert("RGBA"), noise)


def vignette(image):
    width, height = image.size
    overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    for i in range(18):
        inset = -int(width * 0.02 * i)
        alpha = max(0, 5 - i // 4)
        if alpha:
            draw.ellipse((inset, inset, width - inset, height - inset), outline=(30, 25, 20, alpha), width=max(2, width // 120))
    return Image.alpha_composite(image, overlay.filter(ImageFilter.GaussianBlur(30)))


def monogram(draw, size):
    width, height = size
    cx, cy = int(width * 0.5), int(height * 0.84)
    scale = min(width, height) // 14
    draw.line((cx - scale // 2, cy - scale, cx - scale // 2, cy + scale), fill=(*ACCENT, 90), width=3)
    draw.line((cx - scale // 2, cy + scale, cx + scale // 2, cy + scale), fill=(*ACCENT, 90), width=3)


def make(slug, orientation, palette_index, seed):
    rng = random.Random(seed)
    size = SIZES[orientation]
    base = Image.new("RGBA", size, (*PAPER, 255))

    blurred = soft_layer(size, PALETTES[palette_index], rng)
    image = Image.alpha_composite(base, blurred)

    image = add_grain(image, rng)
    image = vignette(image)

    draw = ImageDraw.Draw(image)
    inset = max(28, min(size) // 28)
    draw.rectangle(
        (inset, inset, size[0] - inset, size[1] - inset),
        outline=(*LINE, 255),
        width=2,
    )
    monogram(draw, size)

    image.convert("RGB").save(OUT / f"{slug}.jpg", quality=88, optimize=True, progressive=True)
    print(f"{slug}.jpg {size[0]}x{size[1]}")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for spec in SPECS:
        make(*spec)


if __name__ == "__main__":
    main()
