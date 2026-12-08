import json
import time
from groq import BadRequestError, Groq, RateLimitError
from pydantic import ValidationError

from brand import load_brand_context, load_system_prompt
from config import GROQ_MODEL, required_env
from schemas import SocialPosts
from usage import USAGE


def _client() -> Groq:
    # Groq ka client. Key .env se aati hai
    return Groq(api_key=required_env("GROQ_API_KEY"), timeout=45.0, max_retries=0)


# Strict structured output: model ko exactly yeh 4 string fields deni hain.
SOCIAL_POSTS_SCHEMA = {
    "type": "object",
    "properties": {
        "linkedin": {"type": "string"},
        "x": {"type": "string"},
        "instagram": {"type": "string"},
        "image_prompt": {"type": "string"},
    },
    "required": ["linkedin", "x", "instagram", "image_prompt"],
    "additionalProperties": False,
}


def generate_posts(
    idea: str,
    source_text: str = "",
    feedback: str = "",
    previous: SocialPosts | None = None,
) -> SocialPosts:
    """Idea se teen posts aur ek image prompt banata hai.

    feedback: reviewer ka comment ya checks (rewrite ke liye).
    previous: pichla draft, taake model ko pata ho kya theek karna hai.
    """
    brand = load_brand_context()
    system_prompt = load_system_prompt()
    previous_text = previous.model_dump_json(indent=2) if previous else "None."

    user_prompt = f"""
BRAND CONTEXT:
{brand}

USER IDEA:
{idea}

SOURCE TEXT (if supplied):
{source_text or "No source text supplied."}

PREVIOUS DRAFT (if this is a rewrite):
{previous_text}

FEEDBACK TO APPLY (if this is a rewrite):
{feedback or "No feedback. This is the first draft."}

Create all four required fields.

Keep the output concise:
- LinkedIn: 100 to 150 words.
- X: under 280 characters.
- Instagram: 80 to 120 words, then 5 to 8 hashtags at the end.
- Image prompt: 60 to 100 words.

HARD PUNCTUATION RULE:

The characters "—" and "–" are prohibited anywhere in LinkedIn, X, or Instagram.
Do not generate, keep, or rephrase with these characters.

Before returning JSON, scan all three posts and replace them:
- Replace "—" with a comma, period, colon, or parentheses.
- Replace "–" with a comma, period, colon, or parentheses.

Examples:
Bad: "Custom websites — a better experience"
Good: "Custom websites. A better experience"

Bad: "Custom websites – built for growth"
Good: "Custom websites, built for growth"

This rule applies to the first draft and every correction.
A response containing either character will fail validation.

Return valid JSON only.
"""

    last_error = None

    # Retry invalid model output up to 4 times.
    for _ in range(4):
        try:
            # Retry rate-limit errors separately.
            for rate_attempt in range(4):
                try:
                    response = _client().chat.completions.create(
                        model=GROQ_MODEL,
                        messages=[
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                        response_format={
                            "type": "json_schema",
                            "json_schema": {
                                "name": "social_posts",
                                "strict": True,
                                "schema": SOCIAL_POSTS_SCHEMA,
                            },
                        },
                        temperature=0.2,
                        max_completion_tokens=4096,
                        reasoning_effort="low",
                        include_reasoning=False,
                    )
                    break
                except RateLimitError as exc:
                    if rate_attempt == 3:
                        raise

                    retry_after = exc.response.headers.get("retry-after")
                    try:
                        delay = (
                            float(retry_after.rstrip("s"))
                            if retry_after
                            else 15 * (2 ** rate_attempt)
                        )
                    except ValueError:
                        delay = 15 * (2 ** rate_attempt)

                    print(
                        f"Groq rate limit reached. "
                        f"Retrying in {delay:.1f} seconds..."
                    )
                    time.sleep(delay)

            USAGE.add(response.usage)

            data = json.loads(response.choices[0].message.content or "")
            return SocialPosts.model_validate(data)

        except BadRequestError as exc:
            raise RuntimeError(
                "Groq rejected the generation request. "
                f"Check the model and structured output settings. Details: {exc}"
            ) from exc

        except (json.JSONDecodeError, ValidationError, KeyError, TypeError) as exc:
            last_error = exc
            user_prompt += (
                f"\nYour previous response failed validation: {exc}. "
                "Generate all four required fields again. X must be under 280 characters."
            )

    raise RuntimeError(
        f"Model did not return valid structured posts after 4 attempts: {last_error}"
    )
