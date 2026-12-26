#!/usr/bin/env python3
"""One-off: draws the fallback header images in art/ (run locally, then commit)."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from build import ART

FONT = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
W, H = 1280, 720


def card(slug, label, c1, c2):
    img = Image.new("RGB", (W, H), c1)
    px = img.load()
    for y in range(H):
        for x in range(0, W):
            t = (x / W * 0.65 + y / H * 0.35)
            px[x, y] = tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    g = ImageDraw.Draw(glow)
    g.ellipse((W - 520, -260, W + 260, 520), fill=(255, 255, 255, 34))
    g.ellipse((W - 330, 260, W + 130, 720), outline=(255, 255, 255, 60), width=10)
    g.ellipse((-200, H - 240, 260, H + 220), fill=(0, 0, 0, 50))
    img = Image.alpha_composite(img.convert("RGBA"), glow.filter(ImageFilter.GaussianBlur(2)))
    d = ImageDraw.Draw(img)
    size = 190
    while True:
        f = ImageFont.truetype(FONT, size)
        lines = label.upper().split("\n")
        if max(d.textlength(l, font=f) for l in lines) <= W - 200 or size <= 60:
            break
        size -= 8
    total = len(lines) * size * 1.02
    y = (H - total) / 2 - size * 0.08
    for l in lines:
        d.text((92, y + 5), l, font=f, fill=(0, 0, 0, 90))
        d.text((88, y), l, font=f, fill=(255, 255, 255, 255))
        y += size * 1.02
    d.rectangle((88, y + 26, 268, y + 38), fill=(255, 255, 255, 230))
    img.convert("RGB").save(f"art/{slug}.jpg", quality=86)


for slug, (label, _, c1, c2) in ART.items():
    card(slug, label, c1, c2)
