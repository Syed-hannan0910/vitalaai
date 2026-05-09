#!/usr/bin/env python3
"""
generate_icons.py
=================
Generates all required PWA icon sizes for VitalAI.
Requires: pip install Pillow

Run: python generate_icons.py
Output: icons/ directory with all required PNG files
"""

import os
import math

# ── Try Pillow ────────────────────────────────────────────────
try:
    from PIL import Image, ImageDraw, ImageFont
    HAS_PIL = True
except ImportError:
    HAS_PIL = False
    print("Pillow not found. Install with: pip install Pillow")
    print("Falling back to SVG icon instructions...")

SIZES = [72, 96, 128, 144, 152, 192, 384, 512]
OUT_DIR = "icons"

def make_icon(size, maskable=False):
    """Create a VitalAI icon at the given pixel size."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    pad = int(size * (0.1 if maskable else 0.0))
    inner = size - pad * 2

    # Background gradient (simulate with solid + overlay)
    bg_color = (5, 10, 20, 255)
    draw.rounded_rectangle(
        [pad, pad, pad + inner, pad + inner],
        radius=int(inner * 0.22),
        fill=bg_color
    )

    # Glow ring
    for i in range(3):
        alpha = 40 - i * 12
        draw.ellipse(
            [pad + inner * 0.1 - i*2, pad + inner * 0.1 - i*2,
             pad + inner * 0.9 + i*2, pad + inner * 0.9 + i*2],
            outline=(0, 212, 255, alpha), width=max(1, size // 50)
        )

    # ECG line path
    cx, cy = pad + inner * 0.5, pad + inner * 0.5
    ecg_y = int(cy)
    w = int(inner * 0.7)
    x0 = int(pad + inner * 0.15)
    pts = [
        (x0,               ecg_y),
        (x0 + w * 0.25,    ecg_y),
        (x0 + w * 0.35,    ecg_y - int(inner * 0.22)),
        (x0 + w * 0.45,    ecg_y + int(inner * 0.22)),
        (x0 + w * 0.55,    ecg_y - int(inner * 0.10)),
        (x0 + w * 0.65,    ecg_y),
        (x0 + w,           ecg_y),
    ]
    lw = max(2, size // 32)
    for i in range(len(pts) - 1):
        # Cyan glow
        draw.line([pts[i], pts[i+1]], fill=(0, 212, 255, 80), width=lw + 4)
        # Main line
        draw.line([pts[i], pts[i+1]], fill=(0, 212, 255, 255), width=lw)

    # Heart icon (simple geometric heart)
    hs = int(inner * 0.18)
    hx = int(cx - hs * 0.5)
    hy = int(cy + inner * 0.15)
    draw.ellipse([hx - hs, hy - hs // 2, hx, hy + hs // 2], fill=(255, 45, 85, 200))
    draw.ellipse([hx, hy - hs // 2, hx + hs, hy + hs // 2], fill=(255, 45, 85, 200))
    draw.polygon([
        (hx - hs, hy),
        (hx + hs // 2, hy + hs),
        (hx + hs, hy)
    ], fill=(255, 45, 85, 200))

    return img


def generate_all():
    os.makedirs(OUT_DIR, exist_ok=True)

    if not HAS_PIL:
        print_svg_fallback()
        return

    print(f"Generating {len(SIZES)} icon sizes...")
    for size in SIZES:
        img = make_icon(size, maskable=False)
        path = os.path.join(OUT_DIR, f"icon-{size}.png")
        img.save(path, "PNG")
        print(f"  ✓ {path}")

    # Maskable (safe-zone padded)
    img_m = make_icon(512, maskable=True)
    path_m = os.path.join(OUT_DIR, "icon-maskable.png")
    img_m.save(path_m, "PNG")
    print(f"  ✓ {path_m}")

    # Shortcut icons (tinted variants)
    shortcuts = [
        ("shortcut-sos.png",    (255, 45,  85)),
        ("shortcut-ai.png",     (179, 136, 255)),
        ("shortcut-vitals.png", (0,   212, 255)),
    ]
    for fname, color in shortcuts:
        img_s = Image.new("RGBA", (96, 96), (5, 10, 20, 255))
        draw = ImageDraw.Draw(img_s)
        draw.ellipse([12, 12, 84, 84], fill=(*color, 40), outline=(*color, 200), width=2)
        img_s.save(os.path.join(OUT_DIR, fname), "PNG")
        print(f"  ✓ icons/{fname}")

    print(f"\n✅ All icons generated in '{OUT_DIR}/' directory!")
    print("   Upload these to your project's /icons/ folder.")


def print_svg_fallback():
    """Print SVG you can convert manually at realfavicongenerator.net"""
    svg = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#050a14"/>
      <stop offset="100%" stop-color="#0f1a2e"/>
    </linearGradient>
  </defs>
  <rect width="512" height="512" rx="115" fill="url(#bg)"/>
  <polyline points="64,256 160,256 192,140 224,370 256,210 288,256 448,256"
    fill="none" stroke="#00d4ff" stroke-width="24" stroke-linecap="round" stroke-linejoin="round"/>
  <ellipse cx="210" cy="330" rx="40" ry="28" fill="#ff2d55" opacity=".85"/>
  <ellipse cx="260" cy="330" rx="40" ry="28" fill="#ff2d55" opacity=".85"/>
  <polygon points="185,348 310,348 256,400" fill="#ff2d55" opacity=".85"/>
</svg>'''
    icon_path = os.path.join(OUT_DIR, "icon.svg")
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(icon_path, "w") as f:
        f.write(svg)
    print(f"  ✓ SVG saved: {icon_path}")
    print("\n📌 To generate PNGs:")
    print("  1. Upload icons/icon.svg to https://realfavicongenerator.net")
    print("  2. Download the generated package and copy to /icons/")
    print("  OR install Pillow: pip install Pillow && python generate_icons.py")


if __name__ == "__main__":
    generate_all()
