from config import GROQ_INPUT_PRICE, GROQ_OUTPUT_PRICE


class UsageTracker:
    """Har Groq call ke tokens yahan jama hote hain, taake cost per run nikal sake."""

    def __init__(self) -> None:
        self.calls = 0
        self.input_tokens = 0
        self.output_tokens = 0

    def add(self, usage) -> None:
        # usage woh object hai jo API response mein aata hai (estimate nahi, asli count).
        if usage is None:
            return
        self.calls += 1
        self.input_tokens += getattr(usage, "prompt_tokens", 0) or 0
        self.output_tokens += getattr(usage, "completion_tokens", 0) or 0

    def cost_usd(self) -> float:
        # Formula: tokens x price / 1,000,000
        return (
            self.input_tokens * GROQ_INPUT_PRICE / 1_000_000
            + self.output_tokens * GROQ_OUTPUT_PRICE / 1_000_000
        )

    def summary(self) -> str:
        return (
            f"Groq usage: {self.calls} calls, {self.input_tokens} input tokens, "
            f"{self.output_tokens} output tokens. Paid-price equivalent: "
            f"${self.cost_usd():.6f}. Image generation used a free tier."
        )


USAGE = UsageTracker()
