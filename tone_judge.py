import json

from groq import Groq

from brand import load_brand_context
from config import GROQ_MODEL, required_env
from schemas import SocialPosts
from usage import USAGE

PLATFORMS = ("linkedin", "x", "instagram")

# Flat schema: har platform ke liye pass (true/false) aur ek reason.
_properties = {}
for _name in PLATFORMS:
    _properties[f"{_name}_pass"] = {"type": "boolean"}
    _properties[f"{_name}_reason"] = {"type": "string"}

JUDGE_SCHEMA = {
    "type": "object",
    "properties": _properties,
    "required": list(_properties),
    "additionalProperties": False,
}


def judge_tone(posts: SocialPosts) -> dict[str, list[str]]:
    """Ek LLM judge tone check karta hai. Code se tone check nahi ho sakta.

    Dhyan: judge bhi ek model hai, isliye kabhi ghalti kar sakta hai (README mein likha hai).
    """
    prompt = f"""You are a strict brand reviewer for CodeCrafts.

BRAND BRIEF:
{load_brand_context()}

Judge ONLY the tone of each draft. A draft passes if it sounds like a friendly, capable
developer who explains things simply, with no hype, no unrealistic promises, and no
unexplained jargon. Give a short reason for each draft.

LINKEDIN:
{posts.linkedin}

X:
{posts.x}

INSTAGRAM:
{posts.instagram}
"""
    response = Groq(api_key=required_env("GROQ_API_KEY"), timeout=45.0, max_retries=2).chat.completions.create(
        model=GROQ_MODEL,
        messages=[{"role": "user", "content": prompt}],
        response_format={
            "type": "json_schema",
            "json_schema": {"name": "tone_judgement", "strict": True, "schema": JUDGE_SCHEMA},
        },
        temperature=0,
        max_completion_tokens=2048,
        reasoning_effort="low",
        include_reasoning=False,
    )
    USAGE.add(response.usage)

    try:
        data = json.loads(response.choices[0].message.content or "")
        return {
            name: [] if data[f"{name}_pass"] else [f"Tone: {data[f'{name}_reason']}"]
            for name in PLATFORMS
        }
    except (json.JSONDecodeError, KeyError) as exc:
        raise RuntimeError(f"Tone judge returned an unusable answer: {exc}") from exc
