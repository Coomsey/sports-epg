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


def _place_logo(img, logo, cx, cy, box):
    disc = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(disc).ellipse((cx - box * 0.62, cy - box * 0.62, cx + box * 0.62, cy + box * 0.62),
                                  fill=(255, 255, 255, 34))
    img.alpha_composite(disc.filter(ImageFilter.GaussianBlur(3)))
    if logo is None:
        return
    l = logo.copy()
    l.thumbnail((box, box), Image.LANCZOS)
    shadow = Image.new("RGBA", l.size, (0, 0, 0, 0))
    shadow.putalpha(l.getchannel("A").point(lambda a: a * 0.35))
    img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(6)), (int(cx - l.width / 2 + 4), int(cy - l.height / 2 + 6)))
    img.alpha_composite(l, (int(cx - l.width / 2), int(cy - l.height / 2)))


def logo_name(sport, top, home, sep, away, foot, live, logo1, logo2):
    key = "|".join(["logo2", sport, top, home, sep, away, foot, "1" if live else "0", logo1 or "", logo2 or ""])
    return hashlib.sha1(key.encode("utf-8")).hexdigest()[:14] + ".jpg"


def logo_card(path, top, home, sep, away, foot, live, logo1, logo2, c1, c2):
    """Competition line on top, both clubs' logos with their names under them, and a footer."""
    img = background(c1, c2)
    d = ImageDraw.Draw(img)
    small = ImageFont.truetype(SEMI, 30)
    x, y = 66, 44
    if live:
        d.rounded_rectangle((x, y - 2, x + 78, y + 36), radius=6, fill=(225, 30, 40, 255))
        d.text((x + 13, y), "LIVE", font=ImageFont.truetype(BLACK, 26), fill=(255, 255, 255, 255))
        x += 94
    d.text((x, y - 2), top.upper()[:44], font=small, fill=(255, 255, 255, 215))
    cy, box = 238, 210
    _place_logo(img, logo1, W * 0.25, cy, box)
    _place_logo(img, logo2, W * 0.75, cy, box)
    d = ImageDraw.Draw(img)
    mid = ImageFont.truetype(BLACK, 64)
    word = "AT" if sep == "at" else "V"
    shadow_text(d, (W / 2 - d.textlength(word, font=mid) / 2, cy - 40), word, mid)
    for name, cx in ((home, W * 0.25), (away, W * 0.75)):
        font, _ = fit(d, [name.upper()], BLACK, 46, W / 2 - 60, smallest=26)
        shadow_text(d, (cx - d.textlength(name.upper(), font=font) / 2, cy + box / 2 + 34), name.upper(), font)
    if foot:
        d.text((66, H - 62), foot.upper()[:48], font=small, fill=(255, 255, 255, 200))
    img.convert("RGB").save(path, quality=84)


def show_name(kicker, title, c1, c2):
    key = "|".join(["show1", kicker, title, str(c1), str(c2)])
    return hashlib.sha1(key.encode("utf-8")).hexdigest()[:14] + ".jpg"


def show_card(path, kicker, title, c1, c2):
    """Channel name on top, the show's name in big letters."""
    img = background(c1, c2)
    d = ImageDraw.Draw(img)
    words, lines = title.upper().split(), []
    for w in words:
        if lines and len(lines[-1]) + len(w) < 16:
            lines[-1] += " " + w
        else:
            lines.append(w)
    lines = lines[:3]
    font, size = fit(d, lines, BLACK, 112, W - 150, smallest=40)
    block = 46 + len(lines) * size * 1.04
    y = (H - block) / 2
    d.text((66, y - 2), kicker.upper(), font=ImageFont.truetype(SEMI, 30), fill=(255, 255, 255, 215))
    y += 46
    for l in lines:
        shadow_text(d, (66, y), l, font)
        y += size * 1.04
    d.rectangle((66, y + 16, 200, y + 25), fill=(255, 255, 255, 230))
    img.convert("RGB").save(path, quality=82)
