from pathlib import Path

from PIL import Image, ImageStat

from config import ROOT


def add_logo(image_path: Path, logo_path: Path | None = None) -> Path:
    """Asli CodeCrafts logo image ke bottom right corner mein lagata hai (AI se nahi banwate)."""
    logo = logo_path or ROOT / "assets" / "logo.png"
    if not logo.exists():
        raise FileNotFoundError(
            f"Place the transparent CodeCrafts logo at {logo}. "
            "Do not ask the image model to recreate it."
        )

    base = Image.open(image_path).convert("RGBA")
    mark = Image.open(logo).convert("RGBA")

    # Logo ki width image ki 17 percent, proportion barabr.
    target_width = int(base.width * 0.17)
    scale = target_width / mark.width
    mark = mark.resize((target_width, int(mark.height * scale)), Image.Resampling.LANCZOS)

    # Kinare se thora margin.
    margin = max(24, int(base.width * 0.035))
    x = base.width - mark.width - margin
    y = base.height - mark.height - margin

    # Logo ki jagah black ho to logo ko white kar do,
    region = base.crop((x, y, x + mark.width, y + mark.height)).convert("L")
    if ImageStat.Stat(region).mean[0] < 110:
        white = Image.new("RGBA", mark.size, (255, 255, 255, 0))
        white.putalpha(mark.getchannel("A"))
        mark = white

    # ye part Logo ko blend kr ra taake image mein natural lage.
    alpha = mark.getchannel("A").point(lambda value: int(value * 0.88))
    mark.putalpha(alpha)
    base.alpha_composite(mark, (x, y))

    final_path = ROOT / "assets" / "final" / f"{image_path.stem}_branded.png"
    final_path.parent.mkdir(parents=True, exist_ok=True)
    base.convert("RGB").save(final_path, quality=95)
    return final_path
