import pytest
from pydantic import ValidationError

from schemas import SocialPosts
from validators import check_text

CTA = "DM us to discuss your website project."


def test_x_must_be_under_280():
    # 280 bhi fail hona chahiye (brief: "under 280").
    assert any("under 280" in e for e in check_text("x" * 280, "x"))
    assert not any("under 280" in e for e in check_text(("x" * 200) + " " + CTA, "x"))


def test_instagram_requires_5_to_8_hashtags():
    text = f"Tip for you. {CTA} #a #b #c"
    assert any("hashtags" in e for e in check_text(text, "instagram"))


def test_hashtags_in_the_middle_fail():
    text = f"Tip #web for you. {CTA} #a #b #c #d #e"
    assert any("end of the post" in e for e in check_text(text, "instagram"))


def test_dashes_and_banned_words_fail():
    text = f"This is a game-changer \u2014 really. {CTA}"
    errors = check_text(text, "linkedin")
    assert any("prohibited" in e for e in errors)
    assert any("dash" in e for e in errors)


def test_too_many_emojis_fail():
    text = f"Hi \U0001F600\U0001F600\U0001F600 {CTA}"
    assert any("emojis" in e for e in check_text(text, "linkedin"))


def test_missing_cta_fails():
    assert any("CTA" in e for e in check_text("A normal post without the call.", "linkedin"))


def test_schema_rejects_empty_and_long_x():
    with pytest.raises(ValidationError):
        SocialPosts(linkedin="", x="hello", instagram="y" * 40, image_prompt="z" * 30)
    with pytest.raises(ValidationError):
        SocialPosts(linkedin="l" * 40, x="x" * 280, instagram="y" * 40, image_prompt="z" * 30)
