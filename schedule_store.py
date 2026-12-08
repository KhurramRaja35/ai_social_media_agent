import csv
from datetime import datetime, timedelta
from pathlib import Path

from config import ROOT

# Calendar ke columns: platform, text, image, time, status
FIELDS = ["Platform", "Post_Text", "Image_Path", "Scheduled_Time", "Status"]


def save_approved_posts(posts, image_path: Path) -> Path:
    """Sirf approval ke BAAD call hota hai. Teen rows calendar CSV mein likhta hai."""
    path = ROOT / "data" / "schedule.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    is_new = not path.exists()

    # Kal ka din, aur teen alag time slots.
    start = datetime.now().replace(minute=0, second=0, microsecond=0) + timedelta(days=1)
    rows = [
        ("linkedin", posts.linkedin, start.replace(hour=10)),
        ("x", posts.x, start.replace(hour=12)),
        ("instagram", posts.instagram, (start + timedelta(days=1)).replace(hour=18)),
    ]

    with path.open("a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        if is_new:
            writer.writeheader()  
        for platform, text, scheduled in rows:
            writer.writerow({
                "Platform": platform,
                "Post_Text": text,
                "Image_Path": str(image_path),
                "Scheduled_Time": scheduled.isoformat(timespec="minutes"),
                "Status": "Approved - ready to publish",
            })
    return path
