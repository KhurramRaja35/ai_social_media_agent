from config import ROOT


def load_text(relative_path: str) -> str:
    # Project ki kisi bhi text file ko parhta hai. Na mile to saaf error.
    path = ROOT / relative_path
    if not path.exists():
        raise FileNotFoundError(f"Required project file not found: {path}")
    return path.read_text(encoding="utf-8")


def load_brand_context() -> str:
    return load_text("brand/brand.md")      # brand ki facts aur voice


def load_system_prompt() -> str:
    return load_text("prompts/system.md")   # model ko hidayat
