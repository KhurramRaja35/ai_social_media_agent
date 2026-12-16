import re
from dataclasses import dataclass

from llm import generate_posts
from schemas import SocialPosts
from validators import all_passed, format_failures, validate_posts


def clean_dashes(text: str) -> str:
    """Em dash aur en dash code se hata deta hai (model inhein bar bar likh deta hai)."""
    # Number range: 2-4 jaisa likha ho to "2 to 4" bana do
    text = re.sub(r"(?<=\d)[ \t]*[\u2013\u2014][ \t]*(?=\d)", " to ", text)
    # Baqi sab dashes ko comma bana do
    text = re.sub(r"[ \t]*[\u2013\u2014][ \t]*", ", ", text)
    text = re.sub(r",[ \t]*,", ",", text)                  # double comma saaf
    text = re.sub(r",[ \t]*([.!?:;])", r"\1", text)         # ", ." ko "." bana do
    text = re.sub(r"^[ \t]*,[ \t]*", "", text, flags=re.M)  # line ke shuru ka comma hatao
    return text.strip()


def remove_dashes(posts: SocialPosts) -> SocialPosts:
    # Teeno posts saaf karo. image_prompt post nahi hai, isliye wahi rehta hai.
    return SocialPosts(
        linkedin=clean_dashes(posts.linkedin),
        x=clean_dashes(posts.x),
        instagram=clean_dashes(posts.instagram),
        image_prompt=posts.image_prompt,
    )


@dataclass
class DraftResult:
    posts: SocialPosts                 # aakhri draft (correction ke baad)
    first_posts: SocialPosts           # pehla draft
    first_failures: dict               # pehle draft ke masail
    final_failures: dict               # aakhri draft ke masail
    corrected: bool                    # kya correction ki zaroorat padi?


def draft_with_checks(
    idea: str,
    source_text: str = "",
    feedback: str = "",
    previous: SocialPosts | None = None,
) -> DraftResult:
    """Draft banao, checklist se check karo, fail ho to EK baar masail bata kar theek karwao.

    Agent aur evaluator dono yahi function use karte hain, taake logic ek jaisa rahe.
    """
    # Dashes check se PEHLE saaf hote hain, taake style ki wajah se run na rukay.
    first = remove_dashes(generate_posts(idea, source_text, feedback, previous))
    first_failures = validate_posts(first)

    if all_passed(first_failures):
        return DraftResult(first, first, first_failures, first_failures, False)

    # Check fail hua: pehla draft aur masail model ko wapas bhejo.
    fix_note = (feedback + "\n\n" if feedback else "") + (
        "Fix these problems found by the automatic checks:\n"
        + format_failures(first_failures)
    )
    final = remove_dashes(generate_posts(idea, source_text, fix_note, first))
    return DraftResult(final, first, first_failures, validate_posts(final), True)