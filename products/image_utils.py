"""
Generates clean, professional placeholder product images.
Used by seed_demo_data when no real product photography is available.
Produces a gradient background (color keyed by category) with the
product name and category overlaid, plus a small shop watermark.
"""
import io
import os
from PIL import Image, ImageDraw, ImageFont
from django.core.files.base import ContentFile

PALETTES = {
    'Electronics':            [(37, 99, 235), (30, 64, 175)],
    'Fashion':                [(219, 39, 119), (157, 23, 77)],
    'Home & Living':          [(5, 150, 105), (6, 95, 70)],
    'Sports & Fitness':       [(234, 88, 12), (154, 52, 18)],
    'Books':                  [(124, 58, 237), (76, 29, 149)],
    'Beauty & Personal Care': [(236, 72, 153), (157, 23, 77)],
    'Toys & Kids':            [(8, 145, 178), (14, 116, 144)],
    'Grocery':                [(101, 163, 13), (63, 98, 18)],
    'default':                [(71, 85, 105), (30, 41, 59)],
}

_FONT_PATHS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def _get_font(size):
    for p in _FONT_PATHS:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _wrap_text(draw, text, font, max_width):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        test = (cur + " " + w).strip()
        bbox = draw.textbbox((0, 0), test, font=font)
        if bbox[2] - bbox[0] <= max_width:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def generate_product_image(name, category, size=800, seed_variant=0):
    """Returns a Django ContentFile (JPEG) suitable for ImageField.save()"""
    palette = PALETTES.get(category, PALETTES['default'])
    c1, c2 = palette
    # Slight variant shift so multiple images of the same product differ a bit
    if seed_variant:
        shift = (seed_variant * 17) % 40 - 20
        c1 = tuple(max(0, min(255, v + shift)) for v in c1)

    img = Image.new('RGB', (size, size), c1)
    draw = ImageDraw.Draw(img)
    for y in range(size):
        t = y / size
        r = int(c1[0] + (c2[0] - c1[0]) * t)
        g = int(c1[1] + (c2[1] - c1[1]) * t)
        b = int(c1[2] + (c2[2] - c1[2]) * t)
        draw.line([(0, y), (size, y)], fill=(r, g, b))

    overlay = Image.new('RGBA', img.size, (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)
    odraw.ellipse([size * 0.55, -size * 0.2, size * 1.35, size * 0.6], fill=(255, 255, 255, 26))
    odraw.ellipse([-size * 0.3, size * 0.65, size * 0.35, size * 1.3], fill=(255, 255, 255, 16))
    img = Image.alpha_composite(img.convert('RGBA'), overlay).convert('RGB')
    draw = ImageDraw.Draw(img)

    cat_font = _get_font(int(size * 0.035))
    draw.text((size * 0.08, size * 0.08), category.upper(), font=cat_font, fill=(255, 255, 255))

    name_font = _get_font(int(size * 0.068))
    max_w = size * 0.84
    lines = _wrap_text(draw, name, name_font, max_w)
    if len(lines) > 4:
        lines = lines[:4]
    line_height = int(size * 0.08)
    total_h = line_height * len(lines)
    start_y = (size - total_h) / 2
    for i, line in enumerate(lines):
        bbox = draw.textbbox((0, 0), line, font=name_font)
        w = bbox[2] - bbox[0]
        x = (size - w) / 2
        y = start_y + i * line_height
        draw.text((x + 2, y + 2), line, font=name_font, fill=(0, 0, 0, 60))
        draw.text((x, y), line, font=name_font, fill=(255, 255, 255))

    tag_font = _get_font(int(size * 0.027))
    tag = "SHOP WITH ME"
    bbox = draw.textbbox((0, 0), tag, font=tag_font)
    w = bbox[2] - bbox[0]
    draw.text(((size - w) / 2, size * 0.90), tag, font=tag_font, fill=(255, 255, 255))

    buf = io.BytesIO()
    img.save(buf, format='JPEG', quality=88)
    buf.seek(0)
    return ContentFile(buf.read())
