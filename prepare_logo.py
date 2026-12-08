from pathlib import Path

from PIL import Image

from config import ROOT


def prepare_logo(source: Path, destination: Path | None = None) -> Path:
    """Halke background par kale logo ko transparent PNG mein badalta hai (ek baar chalana hai)."""
    gray = Image.open(source).convert("L")

    # Halka background transparent, gehra logo opaque.
    alpha = gray.point(lambda value: max(0, min(255, int((235 - value) * 3))))
    rgba = Image.new("RGBA", gray.size, (0, 0, 0, 0))
    rgba.putalpha(alpha)

    box = alpha.getbbox()  #  
    if box:
        rgba = rgba.crop(box)

    output = destination or ROOT / "assets" / "logo.png"
    output.parent.mkdir(parents=True, exist_ok=True)
    rgba.save(output)
    return output


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("source", help="Path to the supplied CodeCrafts logo image")
    args = parser.parse_args()
    print(f"Transparent logo saved to: {prepare_logo(Path(args.source))}")
