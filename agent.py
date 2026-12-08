from approval import new_run_code, request_decision
from article import extract_article_text
from config import MAX_REWRITE_ROUNDS
from drafting import draft_with_checks
from image_branding import add_logo
from image_generator import generate_image
from schedule_store import save_approved_posts
from validators import all_passed, format_failures


def _passed_posts(result):
    # Correction ke baad bhi check fail ho to saaf error, chup nahi.
    if not all_passed(result.final_failures):
        raise RuntimeError(
            "Posts still fail the checks after one correction:\n"
            + format_failures(result.final_failures)
        )
    return result.posts


def run_agent(idea: str, url: str | None = None) -> bool:
    """Poora flow: draft, image, approval, calendar. True ka matlab: approve hua."""
    source_text = extract_article_text(url) if url else ""
    if url:
        print("Article text extracted.")

    print("Generating platform-specific posts...")
    posts = _passed_posts(draft_with_checks(idea, source_text))

    print("Generating the image...")
    final_image = add_logo(generate_image(posts.image_prompt))

    run_code = new_run_code()  # is run ka apna code
    for round_number in range(1, MAX_REWRITE_ROUNDS + 2):
        decision, feedback = request_decision(posts, final_image, run_code, round_number)

        if decision == "approve":
            # Calendar mein likhna SIRF yahan hota hai, approval ke baad.
            saved = save_approved_posts(posts, final_image)
            print(f"Approved. Calendar saved: {saved}")
            return True

        if round_number > MAX_REWRITE_ROUNDS:
            print("Maximum rewrite rounds reached. Nothing was scheduled.")
            return False

        print(f"Reviewer feedback: {feedback}")
        # Rewrite: pichla draft aur reviewer ka feedback dono model ko do.
        posts = _passed_posts(draft_with_checks(idea, source_text, feedback, posts))

    return False
