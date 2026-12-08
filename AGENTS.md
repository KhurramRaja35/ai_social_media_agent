# CodeCrafts AI Social Media Agent

## Run
- Install: `uv sync --extra dev`
- Run: `uv run python main.py "your idea here"`
- With a link: `uv run python main.py "your idea" --url "https://example.com/article"`
- Evaluate: `uv run python main.py --evaluate`
- Test: `uv run pytest`

## Rules
- Python 3.12; manage packages with uv.
- Never commit `.env`, API keys, app passwords, or generated private credentials.
- Brand facts live in `brand/brand.md`. System instructions live in `prompts/system.md`.
- Keep modules small and focused. Comments are short, in simple English and Roman Urdu.
- Validate all model output with Pydantic and the checks in `validators.py`.
- Never write content to the calendar before explicit human approval.
- Never silently swallow API, validation, or email errors.
- Every bug fix should have a test.
- Do not claim a post was published; this project only creates a local publishing calendar.
