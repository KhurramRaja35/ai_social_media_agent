from approval import code_in_subject, parse_reply, pick_decision

APPROVER = "me@example.com"


def msg(subject, body, sender=APPROVER):
    return {"from": sender, "subject": subject, "body": body}


def test_approve_variants():
    for text in ["APPROVE", "approved", "Approved, thanks!", "approve\n\nOn Tue, 9 Dec wrote:\n> old"]:
        assert parse_reply(text)[0] == "approve"


def test_approve_with_extra_requests_is_not_approval():
    assert parse_reply("APPROVE but change the opening")[0] == "unknown"


def test_reject_keeps_case_and_multiple_lines():
    decision, feedback = parse_reply("REJECT: Make it Shorter\nand friendlier\n\nOn Tue wrote:\n> x")
    assert decision == "reject"
    assert feedback == "Make it Shorter\nand friendlier"


def test_quoted_text_and_random_text_are_ignored():
    assert parse_reply("> APPROVE")[0] == "unknown"
    assert parse_reply("Hello there")[0] == "unknown"


def test_code_must_match_exactly():
    assert code_in_subject("Re: Posts CC-AB12CD-R1 (Round 1)", "CC-AB12CD-R1")
    assert not code_in_subject("Re: Posts CC-AB12CD-R10", "CC-AB12CD-R1")


def test_stale_approval_from_old_run_is_ignored():
    # Purani run ka APPROVE naye run ko approve nahi kar sakta.
    old = msg("Re: CodeCrafts Social Posts CC-OLD111-R1", "APPROVE")
    assert pick_decision([old], APPROVER, "CC-NEW222-R1") is None


def test_reply_to_round_one_does_not_approve_round_two():
    round_one = msg("Re: CodeCrafts Social Posts CC-NEW222-R1", "APPROVE")
    assert pick_decision([round_one], APPROVER, "CC-NEW222-R2") is None


def test_correct_reply_is_found_and_strangers_are_ignored():
    stranger = msg("Re: CodeCrafts Social Posts CC-NEW222-R1", "APPROVE", sender="x@evil.com")
    mine = msg("Re: CodeCrafts Social Posts CC-NEW222-R1", "REJECT: shorter")
    assert pick_decision([mine, stranger], APPROVER, "CC-NEW222-R1") == ("reject", "shorter")
    assert pick_decision([stranger], APPROVER, "CC-NEW222-R1") is None


def test_own_review_email_is_not_a_decision():
    own = msg("CodeCrafts Social Posts CC-NEW222-R1 (Review Round 1)",
              "Please review the drafts below.\n\nLINKEDIN:\nHello")
    assert pick_decision([own], APPROVER, "CC-NEW222-R1") is None
