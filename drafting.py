from dataclasses import dataclass

from llm import generate_posts
from schemas import SocialPosts
from validators import all_passed, format_failures, validate_posts


@dataclass
class DraftResult:
    posts: SocialPosts                 # aakhri draft (correction ke baad)
    first_posts: SocialPosts           # pehla draft
    first_failures: dict               # pehle draft ke reviews
    final_failures: dict               # aakhri draft ke reviews
    corrected: bool                    # kya correction ki zaroorat padi?


def draft_with_checks(
    idea: str,
    source_text: str = "",
    feedback: str = "",
    previous: SocialPosts | None = None,
) -> DraftResult:
    """Draft banao, checklist se check karo, fail ho to EK baar problems bata kar theek karwao.

    Agent aur evaluator dono yahi function use karte hain, taake logic ek jaisa rahe.
    """
    first = generate_posts(idea, source_text, feedback, previous)
    first_failures = validate_posts(first)

    if all_passed(first_failures):
        return DraftResult(first, first, first_failures, first_failures, False)

    # Check fail hua: pehla draft agr galat hai to model ko wapas bhejo.
    fix_note = (feedback + "\n\n" if feedback else "") + (
    "Fix these problems found by the automatic checks:\n"
    + format_failures(first_failures)
    + "\n\nBefore returning JSON, remove every em dash (—) and en dash (–). "
      "Replace each dash with a comma, period, colon, or parentheses. "
      "Do not return a response containing either character."
)
    final = generate_posts(idea, source_text, fix_note, first)
    return DraftResult(final, first, first_failures, validate_posts(final), True)
