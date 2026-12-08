import csv
import time
from collections import Counter
from pathlib import Path

from config import ROOT
from drafting import draft_with_checks
from tone_judge import judge_tone

PLATFORMS = ("linkedin", "x", "instagram")

IDEAS = [
    "Why businesses need professional websites",
    "Benefits of WooCommerce for online stores",
    "Why website speed matters",
    "React versus traditional website development",
    "Why mobile responsiveness matters",
    "Common WordPress website problems",
    "Why businesses should maintain their websites",
    "The value of custom-coded websites",
    "How GSAP makes websites more interactive",
    "Why website security matters",
]


def _merge(rule_failures: dict, tone_failures: dict) -> dict:
    # Code ke checks aur tone judge ke nateeje ek jagah.
    return {p: rule_failures[p] + tone_failures[p] for p in PLATFORMS}


def _category(failure: str) -> str:
    # Failure ko ek category dete hain, taake summary mein ginti ho sake.
    lowered = failure.lower()
    for key, name in [("prohibited", "banned word"), ("cta", "call to action"),
                      ("dash", "dash"), ("emoji", "emoji"), ("hashtag", "hashtags"),
                      ("tone", "tone"), ("character", "length"), ("short", "length")]:
        if key in lowered:
            return name
    return "other"


def run_evaluation(ideas=IDEAS, output_dir: Path | None = None, pause_seconds: float = 2.0) -> Path:
    """10 ideas x 3 platforms = 30 drafts. Do numbers: pehli koshish aur correction ke baad."""
    out_dir = output_dir or ROOT / "evals"
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []

    for index, idea in enumerate(ideas, start=1):
        print(f"[{index}/{len(ideas)}] Evaluating: {idea}")
        result = draft_with_checks(idea)

        first = _merge(result.first_failures, judge_tone(result.first_posts))
        if result.corrected:
            final = _merge(result.final_failures, judge_tone(result.posts))
        else:
            final = first

        for platform in PLATFORMS:
            rows.append({
                "idea": idea,
                "platform": platform,
                "first_attempt_passed": not first[platform],
                "first_attempt_failures": "; ".join(first[platform]),
                "after_correction_passed": not final[platform],
                "after_correction_failures": "; ".join(final[platform]),
            })
        time.sleep(pause_seconds)  # free tier ki rate limit se bachne ke liye

    csv_path = out_dir / "evaluation_results.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    total = len(rows)
    first_passed = sum(r["first_attempt_passed"] for r in rows)
    final_passed = sum(r["after_correction_passed"] for r in rows)

    lines = [
        "| Stage | Passed | Total | Pass rate |",
        "|---|---:|---:|---:|",
        f"| First attempt | {first_passed} | {total} | {first_passed / total * 100:.1f}% |",
        f"| After one correction | {final_passed} | {total} | {final_passed / total * 100:.1f}% |",
        "",
        "| Platform | First attempt | After correction |",
        "|---|---:|---:|",
    ]
    for platform in PLATFORMS:
        mine = [r for r in rows if r["platform"] == platform]
        lines.append(
            f"| {platform} | {sum(r['first_attempt_passed'] for r in mine)}/{len(mine)} "
            f"| {sum(r['after_correction_passed'] for r in mine)}/{len(mine)} |"
        )

    # Kaun se checks sab se zyada fail hue (pehli koshish mein).
    counts = Counter(
        _category(item) for r in rows if r["first_attempt_failures"]
        for item in r["first_attempt_failures"].split("; ")
    )
    lines += ["", "First attempt failures by check: "
              + (", ".join(f"{name} {n}" for name, n in counts.most_common()) or "none")]

    summary = "\n".join(lines)
    (out_dir / "summary.md").write_text(summary + "\n", encoding="utf-8")
    print("\n" + summary)
    print(f"\nSaved results to: {csv_path}")
    return csv_path
