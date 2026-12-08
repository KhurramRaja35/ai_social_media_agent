import base64
from pathlib import Path

import httpx
from PIL import Image, ImageDraw

from config import CLOUDFLARE_IMAGE_MODEL, ROOT, optional_env

SIZE = 1024


def make_placeholder_image(destination: Path) -> Path:
    """Demo ke liye simple graphic (bina AI ke). Isme koi text nahi hota."""
    image = Image.new("RGB", (SIZE, SIZE))
    draw = ImageDraw.Draw(image)

    # Halka neela gradient background
    for y in range(SIZE):
        shade = int(245 - y * 0.05)
        draw.line([(0, y), (SIZE, y)], fill=(shade - 20, shade - 8, 255 - y // 20))

    # Browser window jaisa shape
    draw.rounded_rectangle((170, 190, 854, 640), radius=28, fill=(255, 255, 255),
                           outline=(30, 41, 70), width=6)
    for i, color in enumerate([(255, 140, 90), (255, 200, 90), (120, 200, 130)]):
        draw.ellipse((200 + i * 38, 215, 224 + i * 38, 239), fill=color)
    draw.rounded_rectangle((200, 270, 520, 420), radius=16, fill=(173, 216, 242))
    draw.rounded_rectangle((545, 270, 824, 345), radius=16, fill=(173, 216, 242))
    draw.rounded_rectangle((545, 365, 824, 420), radius=16, fill=(255, 170, 110))
    draw.rounded_rectangle((200, 445, 824, 600), radius=16, fill=(214, 235, 250))
    # Bottom right corner khali chhodi hai, wahan logo lagega.

    destination.parent.mkdir(parents=True, exist_ok=True)
    image.save(destination, quality=92)
    return destination


def generate_image(prompt: str, output_path: Path | None = None) -> Path:
    destination = output_path or ROOT / "assets" / "generated" / "generated_image.jpg"

    account_id = optional_env("CLOUDFLARE_ACCOUNT_ID")
    token = optional_env("CLOUDFLARE_API_TOKEN")
    if not account_id or not token:
        # Credentials nahi hain: saaf warning dekar placeholder banata ha.
        print("WARNING: Cloudflare credentials not set. Using a simple placeholder image "
              "instead of an AI image (demo mode).")
        return make_placeholder_image(destination)

    url = (f"https://api.cloudflare.com/client/v4/accounts/{account_id}"
           f"/ai/run/{CLOUDFLARE_IMAGE_MODEL}")
    response = httpx.post(
        url,
        headers={"Authorization": f"Bearer {token}"},
        json={"prompt": prompt, "steps": 4},
        timeout=120.0,
    )
    response.raise_for_status()  # API error aaye to, seedha error
    payload = response.json()

    image_b64 = payload.get("result", {}).get("image")
    if not image_b64:
        raise RuntimeError(f"Image API response did not contain result.image: {payload}")

    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(base64.b64decode(image_b64))
    return destination
