import re

from schemas import SocialPosts

# Brand brief ke rules
BANNED_WORDS = [
    "cheap", "guaranteed", "revolutionary", "game-changer",
    "synergy", "ninja", "rockstar",
]
CTA = "dm us to discuss your website project"

X_LIMIT = 280            # X post 280 se KAM honi chahiye
LINKEDIN_MIN = 80
LINKEDIN_MAX = 1300
INSTAGRAM_MAX = 2200
MAX_EMOJIS = 2

HASHTAG_RE = re.compile(r"(?<!\w)#\w+")
EMOJI_RE = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF]")
DASHES = ("\u2014", "\u2013")  # em dash aur en dash, breif mein allowed nahi


def hashtags_only_at_end(text: str) -> bool:
    # Pehle hashtag ke baad sirf hashtags aane chahiye .
    match = HASHTAG_RE.search(text)
    if not match:
        return True
    return all(word.startswith("#") for word in text[match.start():].split())


def check_text(text: str, platform: str) -> list[str]:
    """Ek post ko brand checklist par check karta hai. Khali list ka matlab: pass."""
    failures = []
    lowered = text.lower()

    # Check 1: banned words
    for word in BANNED_WORDS:
        if re.search(rf"\b{re.escape(word)}\b", lowered):
            failures.append(f"Contains prohibited word: {word}")

    # Check 2: call to action
    if CTA not in lowered:
        failures.append("Missing the approved CodeCrafts CTA.")

    # Check 3: dashes, emojis, hashtag position (brand voice ke rules)
    if any(dash in text for dash in DASHES):
        failures.append("Uses an em dash or en dash; use commas or periods instead.")
    if len(EMOJI_RE.findall(text)) > MAX_EMOJIS:
        failures.append(f"Uses more than {MAX_EMOJIS} emojis.")
    if not hashtags_only_at_end(text):
        failures.append("Hashtags must only appear at the end of the post.")

    # Check 4: har platform ki length
    if platform == "x" and len(text) >= X_LIMIT:
        failures.append(f"X post is {len(text)} characters; it must be under {X_LIMIT}.")

    if platform == "linkedin":
        if len(text) < LINKEDIN_MIN:
            failures.append("LinkedIn post is too short to provide useful context.")
        if len(text) > LINKEDIN_MAX:
            failures.append(f"LinkedIn post is {len(text)} characters; the limit is {LINKEDIN_MAX}.")

    if platform == "instagram":
        hashtags = HASHTAG_RE.findall(text)
        if not 5 <= len(hashtags) <= 8:
            failures.append(f"Instagram needs 5 to 8 hashtags; found {len(hashtags)}.")
        if len(text) > INSTAGRAM_MAX:
            failures.append(f"Instagram caption is {len(text)} characters; the limit is {INSTAGRAM_MAX}.")

    return failures


def validate_posts(posts: SocialPosts) -> dict[str, list[str]]:
    # Teeno platforms ko ek saath check kar ry...
    return {
        "linkedin": check_text(posts.linkedin, "linkedin"),
        "x": check_text(posts.x, "x"),
        "instagram": check_text(posts.instagram, "instagram"),
    }


def all_passed(results: dict[str, list[str]]) -> bool:
    return all(not errors for errors in results.values())


def format_failures(results: dict[str, list[str]]) -> str:

    lines = [f"- {platform}: {problem}"
             for platform, problems in results.items() for problem in problems]
    return "\n".join(lines)
