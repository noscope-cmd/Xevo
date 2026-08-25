# =============================================================================
# Xevo — Generatore Logo
# Crea programmaticamente:
#   - assets/logo/xevo_logo.svg   (SVG vettoriale)
#   - assets/logo/xevo_logo.png   (512x512)
#   - assets/logo/xevo_icon.ico   (multi-size 16/32/64/128/256)
#
# Design: quadrato nero, X bianca geometrica al centro, "XEVO" piccolo
# sotto con tracking wide. Niente bordi arrotondati. Sottile glow sulla X.
# =============================================================================
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def build_svg(size: int = 512) -> str:
    """Costruisce la stringa SVG del logo Xevo."""
    s = size
    # Coordinate geometriche per disegnare una X "a barre" spesse
    cx = s // 2
    # Spessore barre della X (proporzionale alla dimensione)
    bar = max(2, s // 10)
    # Dimensione (semi-larghezza) della X
    half = s * 0.22

    # Punti delle due diagonali (parallelogrammi) per la X netta
    # Diagonale 1 (\): da top-left a bottom-right
    d1 = (
        f"M {cx - half},{cx - half - bar/2} "
        f"L {cx - half + bar},{cx - half - bar/2} "
        f"L {cx + half + bar},{cx + half - bar/2} "
        f"L {cx + half},{cx + half + bar/2} "
        f"L {cx - half + bar - bar},{cx - half + bar/2} Z"
    )
    # In modo più semplice e geometrico useremo due <rect> ruotati.

    # Font size della scritta XEVO sotto
    font_size = max(10, int(s * 0.07))
    letter_spacing = int(s * 0.04)
    y_text = int(s * 0.80)

    svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{s}" height="{s}" viewBox="0 0 {s} {s}">
  <!-- Sfondo nero puro, quadrato netto -->
  <rect x="0" y="0" width="{s}" height="{s}" fill="#000000"/>

  <!-- Glow sottile bianco attorno alla X -->
  <defs>
    <filter id="glow" x="-20%" y="-20%" width="140%" height="140%">
      <feGaussianBlur in="SourceGraphic" stdDeviation="{s*0.012}" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
  </defs>

  <!-- X geometrica costruita con due rettangoli ruotati a 45/-45 deg -->
  <g filter="url(#glow)" fill="#FFFFFF">
    <rect x="{cx - bar/2}" y="{cx - half*1.4}" width="{bar}" height="{half*2.8}"
          transform="rotate(45 {cx} {cx})"/>
    <rect x="{cx - bar/2}" y="{cx - half*1.4}" width="{bar}" height="{half*2.8}"
          transform="rotate(-45 {cx} {cx})"/>
  </g>

  <!-- Scritta XEVO sotto, sottile, tracking wide -->
  <text x="{cx}" y="{y_text}" text-anchor="middle"
        font-family="Inter, Segoe UI, Arial, sans-serif"
        font-weight="300" font-size="{font_size}"
        letter-spacing="{letter_spacing}" fill="#FFFFFF">XEVO</text>
</svg>
"""
    return svg


def save_svg(path: str = None, size: int = 512) -> str:
    """Salva il logo SVG su disco."""
    if path is None:
        path = os.path.join(HERE, "xevo_logo.svg")
    svg = build_svg(size)
    with open(path, "w", encoding="utf-8") as f:
        f.write(svg)
    return path


def _draw_logo_pil(size: int = 512):
    """Renderizza il logo come oggetto PIL.Image (PNG)."""
    from PIL import Image, ImageDraw, ImageFont

    img = Image.new("RGBA", (size, size), (0, 0, 0, 255))
    draw = ImageDraw.Draw(img)

    cx = size / 2
    half = size * 0.22
    bar = max(2, size // 10)

    # Disegniamo la X con due "linee spesse"
    p1a = (cx - half, cx - half)
    p1b = (cx + half, cx + half)
    p2a = (cx - half, cx + half)
    p2b = (cx + half, cx - half)
    draw.line([p1a, p1b], fill=(255, 255, 255, 255), width=bar)
    draw.line([p2a, p2b], fill=(255, 255, 255, 255), width=bar)

    # Scritta XEVO sotto
    text = "X E V O"
    font_size = max(10, int(size * 0.07))
    try:
        font = ImageFont.truetype("arial.ttf", font_size)
    except Exception:
        try:
            font = ImageFont.truetype(
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", font_size)
        except Exception:
            font = ImageFont.load_default()

    # Centra il testo
    try:
        bbox = draw.textbbox((0, 0), text, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
    except Exception:
        tw, th = draw.textsize(text, font=font)
    draw.text(((size - tw) / 2, int(size * 0.78)),
              text, fill=(255, 255, 255, 255), font=font)
    return img


def save_png(path: str = None, size: int = 512) -> str:
    """Salva il logo come PNG 512x512."""
    if path is None:
        path = os.path.join(HERE, "xevo_logo.png")
    img = _draw_logo_pil(size)
    img.save(path, "PNG")
    return path


def save_ico(path: str = None) -> str:
    """Salva il logo come ICO multi-size (16/32/64/128/256)."""
    if path is None:
        path = os.path.join(HERE, "xevo_icon.ico")
    sizes = [(16, 16), (32, 32), (64, 64), (128, 128), (256, 256)]
    # Disegniamo la versione 256 e PIL gestirà le miniature
    base = _draw_logo_pil(256).convert("RGBA")
    base.save(path, format="ICO", sizes=sizes)
    return path


def generate_all():
    """Genera tutti i formati del logo."""
    os.makedirs(HERE, exist_ok=True)
    p1 = save_svg()
    print(f"[LOGO] SVG  -> {p1}")
    try:
        p2 = save_png()
        print(f"[LOGO] PNG  -> {p2}")
    except Exception as e:
        print(f"[LOGO] PNG skipped: {e}")
    try:
        p3 = save_ico()
        print(f"[LOGO] ICO  -> {p3}")
    except Exception as e:
        print(f"[LOGO] ICO skipped: {e}")


if __name__ == "__main__":
    generate_all()
