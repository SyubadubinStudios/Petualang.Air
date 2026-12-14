"""Turn the Blender icon renders into Android launcher icons and Google Play graphics.

    blender --background --python tools/build_icon.py -- artifacts/icon
    python tools/build_store_art.py artifacts/icon

Writes (committed outputs, regenerate only when the art changes):
  android/app/src/main/res/mipmap-*/ic_launcher_{foreground,background,monochrome}.png  adaptive icon layers
  docs/play-store/graphics/icon-512.png                 Play Store app icon (512x512, 32-bit PNG)
  docs/play-store/graphics/feature-graphic-1024x500.png Play Store feature graphic (24-bit PNG, no alpha)
Needs Pillow. The title uses Georgia, as the in-game title screen does; another serif is used if absent.
"""
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "android" / "app" / "src" / "main" / "res"
GRAPHICS = ROOT / "docs" / "play-store" / "graphics"
# Adaptive icon layers are 108dp square at each density.
DENSITIES = {"mdpi": 108, "hdpi": 162, "xhdpi": 216, "xxhdpi": 324, "xxxhdpi": 432}
FONT_DIRS = [Path("C:/Windows/Fonts"), Path("/usr/share/fonts/truetype/dejavu"), Path("/Library/Fonts"), Path("/System/Library/Fonts/Supplemental")]


def font(names, size):
    for directory in FONT_DIRS:
        for name in names:
            if (directory / name).exists():
                return ImageFont.truetype(str(directory / name), size)
    return ImageFont.load_default(size)


def save_png(image, path, **options):
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, optimize=True, **options)
    print(f"wrote {path.relative_to(ROOT)} {image.size[0]}x{image.size[1]}")


def launcher_icons(source: Path):
    foreground = Image.open(source / "icon-foreground.png").convert("RGBA")
    background = Image.open(source / "icon-background.png").convert("RGB")
    # Themed (monochrome) icon: the launcher tints the alpha, so keep a clean silhouette.
    alpha = foreground.getchannel("A").point(lambda v: 255 if v > 96 else 0).filter(ImageFilter.GaussianBlur(1.2))
    monochrome = Image.new("RGBA", foreground.size, (255, 255, 255, 0))
    monochrome.putalpha(alpha)
    for density, size in DENSITIES.items():
        folder = RES / f"mipmap-{density}"
        save_png(foreground.resize((size, size), Image.LANCZOS), folder / "ic_launcher_foreground.png")
        save_png(background.resize((size, size), Image.LANCZOS), folder / "ic_launcher_background.png")
        save_png(monochrome.resize((size, size), Image.LANCZOS), folder / "ic_launcher_monochrome.png")


def play_icon(source: Path):
    icon = Image.open(source / "icon-full.png").convert("RGBA").resize((512, 512), Image.LANCZOS)
    save_png(icon, GRAPHICS / "icon-512.png")


def feature_graphic(source: Path):
    width, height = 1024, 500
    art = Image.open(source / "feature-backdrop.png").convert("RGB").resize((width, height), Image.LANCZOS)
    # Darken the open water on the left so the title reads, fading out before the raft.
    shade = Image.new("L", (width, height))
    draw = ImageDraw.Draw(shade)
    for x in range(width):
        draw.line([(x, 0), (x, height)], fill=int(170 * max(0.0, 1 - x / (width * 0.58)) ** 1.4))
    art = Image.composite(Image.new("RGB", art.size, (4, 22, 28)), art, shade)

    title = font(["georgia.ttf", "DejaVuSerif.ttf", "Georgia.ttf"], 82)
    italic = font(["georgiai.ttf", "DejaVuSerif-Italic.ttf", "Georgia Italic.ttf"], 74)
    small = font(["bahnschrift.ttf", "DejaVuSans.ttf", "Arial.ttf"], 17)
    tagline = font(["bahnschrift.ttf", "DejaVuSans.ttf", "Arial.ttf"], 22)
    layer = Image.new("RGBA", art.size, (0, 0, 0, 0))
    text = ImageDraw.Draw(layer)
    cream, gold, mist = (246, 239, 220, 255), (226, 198, 139, 255), (195, 210, 198, 255)
    x = 64
    text.text((x, 132), "P E R J A L A N A N   M E N J A G A   N U S A N T A R A", font=small, fill=mist)
    text.text((x - 4, 160), "PETUALANG", font=title, fill=cream)
    text.text((x, 246), "AIR", font=italic, fill=gold)
    text.text((x, 346), "Ekspedisi Bang Jopi di perairan Nusantara", font=tagline, fill=cream)
    text.text((x, 378), "Offline · tanpa iklan", font=tagline, fill=mist)
    glow = layer.filter(ImageFilter.GaussianBlur(6))
    glow = Image.merge("RGBA", (*Image.new("RGB", glow.size, (0, 0, 0)).split(), glow.getchannel("A").point(lambda v: v * 0.55)))
    art = Image.alpha_composite(Image.alpha_composite(art.convert("RGBA"), glow), layer).convert("RGB")
    save_png(art, GRAPHICS / "feature-graphic-1024x500.png")


def main():
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "artifacts" / "icon"
    launcher_icons(source)
    play_icon(source)
    feature_graphic(source)
    # Guard Play's limits: icon <= 1 MB, feature graphic <= 15 MB and without alpha.
    assert (GRAPHICS / "icon-512.png").stat().st_size <= 1024 * 1024
    with Image.open(GRAPHICS / "feature-graphic-1024x500.png") as image:
        assert image.mode == "RGB" and image.size == (1024, 500)


if __name__ == "__main__":
    main()
