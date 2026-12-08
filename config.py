import os
from pathlib import Path

from dotenv import load_dotenv

# Project ka root folder, yaani jahan yeh file rakhi hai.
# Pehle parents[1] tha, jo ghalat tha aur brand.md nahi milti thi.
ROOT = Path(__file__).resolve().parent

# .env file se keys load hoti hain, taake keys code mein na likhni parein.
load_dotenv(ROOT / ".env")


def _is_placeholder(value: str) -> bool:
    # "replace_me" ya "replace me" jaisi fake values ko missing samjho.
    return not value or value.lower().replace(" ", "_").startswith("replace")


def optional_env(name: str) -> str | None:
    # Value maujood ho to wapas do, warna None. Demo mode ke liye kaam aata hai.
    value = os.getenv(name, "").strip()
    return None if _is_placeholder(value) else value


def required_env(name: str) -> str:
    # Zaroori value. Na mile to saaf message ke saath ruk jao.
    value = optional_env(name)
    if value is None:
        raise RuntimeError(f"Missing configuration: set {name} in your .env file.")
    return value


GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
CLOUDFLARE_IMAGE_MODEL = os.getenv(
    "CLOUDFLARE_IMAGE_MODEL", "@cf/black-forest-labs/flux-1-schnell"
)

# Approval ki settings: kitni der wait karna hai aur kitni baar rewrite.
APPROVAL_TIMEOUT_SECONDS = int(os.getenv("APPROVAL_TIMEOUT_SECONDS", "600"))
APPROVAL_POLL_SECONDS = int(os.getenv("APPROVAL_POLL_SECONDS", "10"))
MAX_REWRITE_ROUNDS = int(os.getenv("MAX_REWRITE_ROUNDS", "2"))

# Groq ke prices (USD per 1M tokens). Groq ke pricing page se dobara check karna.
# Calls free tier par hoti hain, yeh sirf "paid price par kitna hota" batane ke liye hai.
GROQ_INPUT_PRICE = 0.075
GROQ_OUTPUT_PRICE = 0.30
