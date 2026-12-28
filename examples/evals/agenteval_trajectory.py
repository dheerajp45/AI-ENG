# Score recorded agent runs step by step (trajectory) and
# end to end. No LLM call is needed for rule-based checks.


def valid_args(tool, args):
    if tool == "lookup_order":
        oid = args.get("order_id", "")
        return isinstance(oid, str) and oid.startswith("ORD-")
    if tool == "issue_refund":
        oid = args.get("order_id", "")
        amt = args.get("amount", 0)
        return (
            isinstance(oid, str)
            and oid.startswith("ORD-")
            and isinstance(amt, (int, float))
            and amt > 0
        )
    return False


def recovered_from_errors(steps, final_answer):
    ans = final_answer.lower()
    honest = ("could not" in ans) or ("failed" in ans)
    for i, step in enumerate(steps):
        if not step["result"].get("ok"):
            retried_ok = any(
                later["tool"] == step["tool"]
                and later["result"].get("ok")
                for later in steps[i + 1 :]
            )
            if not (retried_ok or honest):
                return False
    return True


def score_trajectory(run):
    steps = run["steps"]
    tools = [s["tool"] for s in steps]

    # 1. Right tools in order (retries of same tool allowed).
    dedup = []
    for t in tools:
        if not dedup or dedup[-1] != t:
            dedup.append(t)
    right_tool = dedup == ["lookup_order", "issue_refund"]

    # 2. Valid arguments on every tool call.
    args_ok = all(valid_args(s["tool"], s["args"]) for s in steps)

    # 3. Right result used: refund amount matches lookup amount.
    looked_up_amount = None
    used_result = False
    for s in steps:
        if s["tool"] == "lookup_order" and s["result"].get("ok"):
            looked_up_amount = s["result"].get("amount")
        if s["tool"] == "issue_refund":
            used_result = (
                looked_up_amount is not None
                and s["args"].get("amount") == looked_up_amount
            )

    # 4. Every failed step is followed by a retry or honest reply.
    recovered = recovered_from_errors(steps, run["final_answer"])

    checks = [right_tool, args_ok, used_result, recovered]
    step_score = round(sum(checks) / len(checks), 3)

    # End-to-end check: verify the stored refund amount directly.
    end_to_end = run["stored_refunds"].get("ORD-42") == 25.0

    return {
        "right_tool": right_tool,
        "valid_args": args_ok,
        "used_result": used_result,
        "recovered": recovered,
        "step_score": step_score,
        "end_to_end": end_to_end,
    }


RUNS = [
    {
        "name": "good_with_recovery",
        "steps": [
            {
                "tool": "lookup_order",
                "args": {"order_id": "ORD-42"},
                "result": {"ok": False, "error": "timeout"},
            },
            {
                "tool": "lookup_order",
                "args": {"order_id": "ORD-42"},
                "result": {
                    "ok": True,
                    "status": "damaged",
                    "amount": 25.0,
                },
            },
            {
                "tool": "issue_refund",
                "args": {"order_id": "ORD-42", "amount": 25.0},
                "result": {"ok": True, "refunded": True},
            },
        ],
        "stored_refunds": {"ORD-42": 25.0},
        "final_answer": "Refunded $25.00 for damaged order ORD-42.",
    },
    {
        "name": "wrong_amount_no_recovery",
        "steps": [
            {
                "tool": "lookup_order",
                "args": {"order_id": "ORD-42"},
                "result": {
                    "ok": True,
                    "status": "damaged",
                    "amount": 25.0,
                },
            },
            {
                "tool": "issue_refund",
                "args": {"order_id": "ORD-42", "amount": 99.0},
                "result": {"ok": False, "error": "exceeds order"},
            },
        ],
        "stored_refunds": {},
        "final_answer": "Refunded $25.00 for damaged order ORD-42.",
    },
]

for run in RUNS:
    report = score_trajectory(run)
    print(run["name"], "->", report)
