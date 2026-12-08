import agent
import schedule_store
from drafting import DraftResult
from schemas import SocialPosts

CTA = "DM us to discuss your website project."

POSTS = SocialPosts(
    linkedin=f"Slow websites lose visitors. A quick speed check often finds simple fixes. {CTA}",
    x=f"Slow site? A speed check can find simple fixes. {CTA}",
    instagram=f"Is your site slow? Small fixes help. {CTA} #web #speed #seo #design #business",
    image_prompt="A clean flat vector illustration of a laptop on a desk, calm mood, empty corner.",
)


def fake_draft(*args, **kwargs):
    return DraftResult(POSTS, POSTS, {}, {"linkedin": [], "x": [], "instagram": []}, False)


def setup(monkeypatch, tmp_path, decisions):
    # Asli API ya email nahi chalte. Sirf flow check hota hai.
    monkeypatch.setattr(agent, "MAX_REWRITE_ROUNDS", 2)  # .env ki value se test na badle
    monkeypatch.setattr(schedule_store, "ROOT", tmp_path)
    monkeypatch.setattr(agent, "draft_with_checks", fake_draft)
    monkeypatch.setattr(agent, "generate_image", lambda prompt: tmp_path / "img.jpg")
    monkeypatch.setattr(agent, "add_logo", lambda path: path)
    answers = iter(decisions)
    monkeypatch.setattr(agent, "request_decision", lambda *a, **k: next(answers))


def test_nothing_is_scheduled_without_approval(monkeypatch, tmp_path):
    setup(monkeypatch, tmp_path, [("reject", "no"), ("reject", "no"), ("reject", "no")])
    assert agent.run_agent("idea") is False
    assert not (tmp_path / "data" / "schedule.csv").exists()


def test_schedule_written_only_after_approve(monkeypatch, tmp_path):
    setup(monkeypatch, tmp_path, [("reject", "shorter"), ("approve", "")])
    assert agent.run_agent("idea") is True
    rows = (tmp_path / "data" / "schedule.csv").read_text(encoding="utf-8").splitlines()
    assert len(rows) == 4  # header + 3 rows
