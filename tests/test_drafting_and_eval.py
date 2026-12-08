import drafting
import evaluator
from schemas import SocialPosts

CTA = "DM us to discuss your website project."


def make(x_text):
    return SocialPosts(
        linkedin=f"Slow websites lose visitors. A quick speed check finds fixes. {CTA}",
        x=x_text,
        instagram=f"Is your site slow? {CTA} #web #speed #seo #design #business",
        image_prompt="A clean flat vector illustration of a laptop on a desk, calm mood.",
    )


GOOD = make(f"Slow site? Check speed. {CTA}")
BAD = make("Slow site? Check speed.")  # CTA missing


def test_one_correction_when_first_draft_fails(monkeypatch):
    drafts = iter([BAD, GOOD])
    monkeypatch.setattr(drafting, "generate_posts", lambda *a, **k: next(drafts))
    result = drafting.draft_with_checks("idea")
    assert result.corrected
    assert result.first_failures["x"] and not result.final_failures["x"]


def test_no_correction_when_first_draft_passes(monkeypatch):
    monkeypatch.setattr(drafting, "generate_posts", lambda *a, **k: GOOD)
    assert not drafting.draft_with_checks("idea").corrected


def test_evaluation_reports_two_pass_rates(monkeypatch, tmp_path):
    drafts = iter([BAD, GOOD, GOOD])  # idea 1 pehle fail phir theek, idea 2 pehli baar theek
    monkeypatch.setattr(drafting, "generate_posts", lambda *a, **k: next(drafts))
    monkeypatch.setattr(
        evaluator, "judge_tone", lambda posts: {"linkedin": [], "x": [], "instagram": []}
    )
    evaluator.run_evaluation(["idea one", "idea two"], output_dir=tmp_path, pause_seconds=0)
    summary = (tmp_path / "summary.md").read_text(encoding="utf-8")
    assert "First attempt | 5 | 6" in summary
    assert "After one correction | 6 | 6" in summary
