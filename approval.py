import email
import imaplib
import re
import secrets
import smtplib
import time
from email.header import decode_header
from email.message import EmailMessage
from email.utils import parseaddr
from pathlib import Path

from config import (
    APPROVAL_POLL_SECONDS,
    APPROVAL_TIMEOUT_SECONDS,
    optional_env,
    required_env,
)

# "APPROVE", "approved", "Approved, thanks!" sab chalenge. "APPROVE but change X" nahi.
APPROVE_RE = re.compile(
    r"^approved?\b[\s.,!]*(thanks|thank you|looks good|great)?[\s.,!]*$", re.IGNORECASE
)
# "REJECT: feedback" (feedback kai lines ka ho sakta hai, original case ke saath).
REJECT_RE = re.compile(r"^\s*reject\s*:?\s*(.*)$", re.IGNORECASE | re.DOTALL)


def new_run_code() -> str:
    # Har run ka apna random code. Isse purane replies naye run ko approve nahi kar sakte.
    return "CC-" + secrets.token_hex(3).upper()


def email_configured() -> bool:
    # Gmail ki teeno settings maujood hain? Nahi to terminal approval use hoga.
    names = ("GMAIL_ADDRESS", "GMAIL_APP_PASSWORD", "APPROVER_EMAIL")
    return all(optional_env(name) for name in names)


def _top_of_reply(body: str) -> str:
    # Reply ka sirf naya hissa lo. Neeche quote kiya hua purana email kaat do.
    text = re.split(r"\n\s*On .*?wrote:", "\n" + body, maxsplit=1, flags=re.DOTALL)[0]
    lines = [line for line in text.splitlines() if not line.strip().startswith(">")]
    return "\n".join(lines).strip()


def parse_reply(body: str) -> tuple[str, str]:
    """Reply se (decision, feedback) nikalta hai. decision: approve, reject ya unknown."""
    text = _top_of_reply(body)
    if not text:
        return "unknown", ""

    first_line = next((line.strip() for line in text.splitlines() if line.strip()), "")
    if APPROVE_RE.match(first_line):
        return "approve", ""

    match = REJECT_RE.match(text)
    if match:
        feedback = match.group(1).strip() or "Please improve the drafts."
        return "reject", feedback

    return "unknown", ""


def code_in_subject(subject: str, review_code: str) -> bool:
    # Code poora match hona chahiye (R1 ko R10 se confuse na kare).
    return re.search(rf"(?<![\w-]){re.escape(review_code)}(?![\w-])", subject) is not None


def pick_decision(messages: list[dict], approver: str, review_code: str):
    """Messages mein se is review code ka jawab dhoondta hai. Na mile to None.

    Sirf approver ke woh messages jin ke subject mein YEH code ho. Purane codes ignore.
    """
    for message in reversed(messages):  # naya message pehle
        if message["from"].lower() != approver.lower():
            continue
        if not code_in_subject(message["subject"], review_code):
            continue
        decision, feedback = parse_reply(message["body"])
        if decision != "unknown":
            return decision, feedback
    return None


def send_review_email(posts, image_path: Path, review_code: str, round_number: int) -> None:
    sender = required_env("GMAIL_ADDRESS")
    password = required_env("GMAIL_APP_PASSWORD")
    recipient = required_env("APPROVER_EMAIL")

    message = EmailMessage()
    message["Subject"] = f"CodeCrafts Social Posts {review_code} (Review Round {round_number})"
    message["From"] = sender
    message["To"] = recipient
    message.set_content(
        "Please review the drafts below.\n\n"
        f"LINKEDIN:\n{posts.linkedin}\n\n"
        f"X:\n{posts.x}\n\n"
        f"INSTAGRAM:\n{posts.instagram}\n\n"
        "Reply APPROVE to approve all three posts.\n"
        "Reply REJECT: followed by your feedback to request a rewrite.\n"
        "Example: REJECT: Make the opening more specific and less salesy.\n"
        "Keep the subject line as it is, because it contains the review code.\n\n"
        "Nothing is added to the calendar until approval."
    )

    if image_path.exists():
        subtype = "png" if image_path.suffix.lower() == ".png" else "jpeg"
        message.add_attachment(
            image_path.read_bytes(), maintype="image", subtype=subtype, filename=image_path.name
        )

    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as smtp:
        smtp.login(sender, password)
        smtp.send_message(message)


def _decode_header_value(value: str) -> str:
    parts = decode_header(value or "")
    return "".join(
        part.decode(enc or "utf-8", errors="replace") if isinstance(part, bytes) else part
        for part, enc in parts
    )


def _extract_body(message) -> str:
    # Plain text hissa nikalo (attachment nahi).
    if message.is_multipart():
        for part in message.walk():
            if part.get_content_type() == "text/plain" and not part.get_filename():
                payload = part.get_payload(decode=True) or b""
                return payload.decode(part.get_content_charset() or "utf-8", errors="replace")
        return ""
    payload = message.get_payload(decode=True) or b""
    return payload.decode(message.get_content_charset() or "utf-8", errors="replace")


def wait_for_reply(review_code: str) -> tuple[str, str]:
    sender = required_env("GMAIL_ADDRESS")
    password = required_env("GMAIL_APP_PASSWORD")
    approver = required_env("APPROVER_EMAIL")

    deadline = time.time() + APPROVAL_TIMEOUT_SECONDS
    print(f"Waiting for a reply from {approver} with code {review_code}...")

    while time.time() < deadline:
        try:
            with imaplib.IMAP4_SSL("imap.gmail.com") as mailbox:
                mailbox.login(sender, password)
                mailbox.select("INBOX")
                # Sirf approver ke messages, aur unmein se aakhri 20.
                status, data = mailbox.search(None, "FROM", f'"{approver}"')
                messages = []
                if status == "OK" and data and data[0]:
                    for message_id in data[0].split()[-20:]:
                        status, raw = mailbox.fetch(message_id, "(RFC822)")
                        if status != "OK" or not raw or not raw[0]:
                            continue
                        parsed = email.message_from_bytes(raw[0][1])
                        messages.append({
                            "from": parseaddr(parsed.get("From", ""))[1],
                            "subject": _decode_header_value(parsed.get("Subject", "")),
                            "body": _extract_body(parsed),
                        })
                result = pick_decision(messages, approver, review_code)
                if result:
                    return result
        except (imaplib.IMAP4.error, OSError) as exc:
            print(f"Email check failed: {exc}")  # error chhupaya nahi, dikhaya hai

        time.sleep(APPROVAL_POLL_SECONDS)

    raise TimeoutError(
        "No approval reply received before timeout. Nothing was added to the calendar."
    )


def console_decision() -> tuple[str, str]:
    # Gmail set nahi ho to approval terminal mein hoti hai (insaan phir bhi khud decide karta hai).
    print("Gmail approval is not configured, so you approve here in the terminal.")
    while True:
        answer = input("Type APPROVE, or REJECT: your feedback > ")
        decision, feedback = parse_reply(answer)
        if decision != "unknown":
            return decision, feedback
        print("Please start with APPROVE or REJECT:")


def request_decision(posts, image_path: Path, run_code: str, round_number: int):
    """Approval maangta hai aur (decision, feedback) wapas deta hai."""
    review_code = f"{run_code}-R{round_number}"
    if email_configured():
        send_review_email(posts, image_path, review_code, round_number)
        return wait_for_reply(review_code)

    print(f"\n--- Review round {round_number} ---")
    print(f"LINKEDIN:\n{posts.linkedin}\n\nX:\n{posts.x}\n\nINSTAGRAM:\n{posts.instagram}")
    print(f"\nImage saved at: {image_path}\n")
    return console_decision()
