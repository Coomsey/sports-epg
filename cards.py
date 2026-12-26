"""Draws the header images: one per sport (art/) and one per match-up (art/match/)."""
import hashlib, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
BLACK = os.path.join(HERE, "fonts", "InterDisplay-Black.otf")
SEMI = os.path.join(HERE, "fonts", "InterDisplay-SemiBold.otf")
W, H = 960, 540


def background(c1, c2):
    mid = tuple((a + b) // 2 for a, b in zip(c1, c2))
    img = Image.new("RGB", (2, 2))
    img.putdata([c1, mid, mid, c2])
    img = img.resize((W, H), Image.BILINEAR).convert("RGBA")
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    g = ImageDraw.Draw(glow)
    g.ellipse((W - 390, -195, W + 195, 390), fill=(255, 255, 255, 30))
    g.ellipse((W - 250, 195, W + 100, 545), outline=(255, 255, 255, 55), width=8)
    g.ellipse((-150, H - 180, 195, H + 165), fill=(0, 0, 0, 50))
    return Image.alpha_composite(img, glow.filter(ImageFilter.GaussianBlur(2)))


def fit(draw, lines, path, start, max_width, smallest=34):
    size = start
    while size > smallest:
        font = ImageFont.truetype(path, size)
        if max(draw.textlength(l, font=font) for l in lines) <= max_width:
            return font, size
        size -= 4
    return ImageFont.truetype(path, smallest), smallest


def shadow_text(draw, xy, text, font, fill=(255, 255, 255, 255)):
    draw.text((xy[0] + 3, xy[1] + 4), text, font=font, fill=(0, 0, 0, 90))
    draw.text(xy, text, font=font, fill=fill)


def sport_card(path, label, c1, c2):
    img = background(c1, c2)
    d = ImageDraw.Draw(img)
    lines = label.upper().split("\n")
    font, size = fit(d, lines, BLACK, 144, W - 150)
    y = (H - len(lines) * size * 1.02) / 2 - size * 0.08
    for l in lines:
        shadow_text(d, (66, y), l, font)
        y += size * 1.02
    d.rectangle((66, y + 20, 200, y + 29), fill=(255, 255, 255, 230))
    img.convert("RGB").save(path, quality=84)


def match_name(sport, top, home, sep, away, foot, live):
    key = "|".join([sport, top, home, sep, away, foot, "1" if live else "0"])
    return hashlib.sha1(key.encode("utf-8")).hexdigest()[:14] + ".jpg"


def match_card(path, top, home, sep, away, foot, live, c1, c2):
    """Top line, then the two sides in big letters, then a small footer."""
    img = background(c1, c2)
    d = ImageDraw.Draw(img)
    small = ImageFont.truetype(SEMI, 30)
    lines = [f"{home} {sep}".upper(), away.upper()]
    font, size = fit(d, lines, BLACK, 104, W - 170)
    block = 44 + len(lines) * size * 1.04 + (46 if foot else 0)
    y = (H - block) / 2
    x = 66
    if live:
        d.rounded_rectangle((x, y - 2, x + 78, y + 36), radius=6, fill=(225, 30, 40, 255))
        d.text((x + 13, y), "LIVE", font=ImageFont.truetype(BLACK, 26), fill=(255, 255, 255, 255))
        x += 94
    d.text((x, y - 2), top.upper()[:44], font=small, fill=(255, 255, 255, 215))
    y += 46
    for l in lines:
        shadow_text(d, (66, y), l, font)
        y += size * 1.04
    if foot:
        d.text((66, y + 12), foot.upper()[:48], font=small, fill=(255, 255, 255, 200))
    img.convert("RGB").save(path, quality=82)
