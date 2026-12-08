# CodeCrafts AI Social Media Agent

Takes one idea (or one article link) and writes LinkedIn, X and Instagram posts in the
CodeCrafts brand voice, generates a matching image with the real CodeCrafts logo on it,
and asks a human to approve by email. Nothing is added to the publishing calendar until
the human replies APPROVE.

## Why CodeCrafts

CodeCrafts is a web development agency I started building as I learned WordPress, WooCommerce, React, Next.js, GSAP, and bug fixing. It was not an established business, it was an attempt to start freelancing or an online business.. I started an Instagram page for
it but stopped posting, because writing posts regularly took more time than I had. This agent
solves that: one idea in, three on-brand posts and an image out, and I approve before anything
is scheduled. A real brand also means I can judge whether the drafts really sound right.

## How it works

```mermaid
flowchart TD
    A["Idea or article link"] --> B["Draft posts with Groq"]
    B --> C{"Brand checks pass?"}
    C -- "no" --> D["One correction, problems listed"]
    D --> C2{"Checks pass now?"}
    C2 -- "no" --> X["Stop with a clear error"]
    C -- "yes" --> E["Generate image with Cloudflare FLUX"]
    C2 -- "yes" --> E
    E --> F["Add the real logo with Pillow"]
    F --> G["Send drafts and image for approval"]
    G --> H{"Human reply"}
    H -- "REJECT: feedback" --> I["Rewrite with the feedback"]
    I --> C
    H -- "APPROVE" --> J["Write rows to data/schedule.csv"]
```

## Quick start for reviewers (only a free Groq key needed)

1. Install [uv](https://docs.astral.sh/uv/), then in the repo folder run `uv sync --extra dev`
2. Copy `.env.example` to `.env` (Windows PowerShell: `Copy-Item .env.example .env`)
3. Put your Groq key in `.env` as `GROQ_API_KEY`
4. Run `uv run python main.py "Why website speed matters"`

Without Cloudflare or Gmail credentials the agent runs in **demo mode**: it prints a warning,
uses a simple placeholder image instead of an AI image, and asks you to approve in the terminal
(type `APPROVE` or `REJECT: your feedback`). A human still has to say yes before anything is saved.

## Full setup

| Variable | Where to get it | If missing |
|---|---|---|
| GROQ_API_KEY | console.groq.com (free) | The agent stops with a clear message |
| GROQ_MODEL | for example `openai/gpt-oss-20b` | Uses that default |
| CLOUDFLARE_ACCOUNT_ID, CLOUDFLARE_API_TOKEN | Cloudflare dashboard, Workers AI (free allowance) | Demo mode placeholder image |
| GMAIL_ADDRESS, GMAIL_APP_PASSWORD, APPROVER_EMAIL | Gmail with 2-Step Verification, then create an App Password | Approval in the terminal |

Also needed: the transparent logo at `assets/logo.png` (included). To make one from a new logo,
run `uv run python prepare_logo.py path/to/logo.jpg`.

## Commands

```bash
uv run python main.py "your idea"                              # one idea
uv run python main.py "your idea" --url "https://example.com"  # idea plus article text
uv run python main.py --evaluate                               # evaluation, 10 ideas
uv run pytest                                                  # tests
```

## Approval

The email subject has a unique code for each run and round, for example `CC-3FA9B2-R1`.
Reply to that email (keep the subject) with:

- `APPROVE` to approve all three posts
- `REJECT: your feedback` to get a rewrite using your feedback (up to 2 rewrites)

Replies with an old code are ignored, so an earlier approval can never approve a new draft.
If nobody replies before the timeout, the run stops and nothing is scheduled.
Tests in `tests/test_agent_flow.py` and `tests/test_approval.py` prove both rules.

![A sample branded image](docs/sample_image.png)

Sample calendar rows are in `docs/sample_schedule.csv`.

## Brand checklist

| Checklist item | How it is checked |
|---|---|
| Tone | An LLM judge, in the evaluation only (see limits below) |
| Length per platform | Code: X under 280, LinkedIn 80 to 1300, Instagram up to 2200 characters |
| No banned words | Code, using the list in `brand/brand.md` |
| Call to action | Code: every post must contain "DM us to discuss your website project." |

Code also checks the brand voice rules: no em or en dashes, at most 2 emojis, hashtags only at
the end, and 5 to 8 hashtags on Instagram.

## Evaluation (10 ideas, 30 drafts)

Run `uv run python main.py --evaluate`. Results are in `evals/evaluation_results.csv` and
`evals/summary.md`. A draft passes only if all checks pass, including the tone judge.

| Stage | Passed | Total | Pass rate |
|---|---:|---:|---:|
| First attempt | 20 | 30 | 66.7% |
| After one correction | 24 | 30 | 80.0% |

| Platform | First attempt | After correction |
|---|---:|---:|
| linkedin | 7/10 | 8/10 |
| x | 8/10 | 10/10 |
| instagram | 5/10 | 6/10 |

First attempt failures by check: dash 10, other 10

The first-attempt rate shows how good the prompt is. The after-correction rate shows what the
correction step adds. Failures from the first attempt are listed per check in the summary.

What I changed because of the results: [WRITE 2 OR 3 TRUE SENTENCES, for example which check
failed most and what you changed in the prompt].

## Cost per run

The agent prints the Groq token usage at the end of every run, read from the API response.
Groq calls used the free tier, so the figure is the paid-price equivalent at $0.075 per 1M
input tokens and $0.30 per 1M output tokens (check the Groq pricing page).

| Run | Input tokens | Output tokens | Paid-price equivalent |
| One idea, no rewrite | 1860 input tokens | 517 output tokens |  $0.000295 |
| Evaluation (10 ideas) | 56168 input tokens | 9959 output tokens |  $0.007200 |

Image generation used the free Cloudflare Workers AI allowance. Email costs nothing.

## Decisions

- **Python, not n8n:** the brief allows both. I built Assignment 3 in Python, and small
  functions are easy to test and explain.
- **Groq with strict JSON schema:** the model must return exactly four fields, and Pydantic and
  the brand checks validate them. One correction pass sends the problems back to the model.
- **Rules in code, not in the prompt only:** models miscount characters, so length, banned words,
  call to action and hashtags are checked in code.
- **Cloudflare FLUX for images:** Google's image API needs paid billing. Cloudflare Workers AI
  has a free allowance and works with a simple HTTP call.
- **The AI draws no logo and no text:** image models spell badly. The real logo is added with
  Pillow, and turns white if the corner is dark.
- **One square image for all platforms:** simple and enough for the core goal. Per-platform crops
  are future work.
- **Email approval with a run code:** fastest to build and demo. The code stops old replies from
  approving new drafts. Without Gmail the agent asks in the terminal.
- **CSV calendar:** posting directly needs platform API access, so approved posts are saved as
  calendar rows only. The project never claims a post was published.
- **The brand brief is one file:** `brand/brand.md` feeds the prompt and the evaluation.

## Project structure

```text
main.py            command line entry point
agent.py           full flow: draft, image, approval, calendar
drafting.py        draft, check, one correction (used by agent and evaluator)
llm.py             Groq call with strict JSON schema
validators.py      brand checklist in code
tone_judge.py      LLM tone check (evaluation)
approval.py        email or terminal approval, run codes
image_generator.py Cloudflare FLUX, or a placeholder in demo mode
image_branding.py  adds the real logo
schedule_store.py  writes the calendar CSV
evaluator.py       10-idea evaluation
brand/ prompts/    brand brief and system prompt
tests/             pytest tests
evals/ docs/       evaluation results and samples
```

## Limitations

- The tone judge is a model too, so it can be wrong or too lenient. I review its reasons by hand.
- The first draft often fails strict checks such as dashes or hashtag position, which is why the
  correction step exists.
- Image models sometimes draw fake text. The prompt asks them not to, and a human reviews images.
- Posts are not published automatically. Email approval needs a Gmail App Password.

## Security

`.env` is never committed. Keys are read from environment variables only. If a key was ever
committed, revoke it and create a new one.

## Demo
Link: 
