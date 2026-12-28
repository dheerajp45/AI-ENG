# Bad versus good tool design, in plain Python. No model is used.
# The good tools are the same ones the MCP server offers, so you
# can see the real difference in size, errors, paging and retries.
import json
import textwrap

from mcp.server.mcpserver.exceptions import ToolError

from mcp_server import REFUNDED, ORDERS, find_orders, refund_order

# ---- Bad example 1: a listing tool ----------------------------

def bad_find_orders(status):
    # BAD: no page, no limit, every field, and a vague error.
    if status not in ("open", "shipped", "closed"):
        raise ToolError("Error")
    rows = [o for o in ORDERS if o["status"] == status]
    return json.dumps(rows, indent=2)  # the whole history, too


# ---- Bad and good answers to the same question -----------------

print("== Listing open orders ==")
bad_text = bad_find_orders("open")
good_result = find_orders("open")  # page 1, 10 items, fixed limit
good_text = json.dumps(good_result)
print("bad  answer size:", len(bad_text), "characters")
print("good answer size:", len(good_text), "characters")
ids = [i["id"] for i in good_result["items"]]
print("good answer ids:", " ".join(ids))

# ---- Errors: one says nothing useful, one says what to do ------

print("\n== Bad inputs ==")
for make_error in (
    lambda: bad_find_orders("Open"),
    lambda: find_orders("open", page=0),
    lambda: find_orders("open", limit=50),
):
    try:
        make_error()
    except ToolError as error:
        print("error:")
        print(textwrap.fill(str(error), 66,
              initial_indent="  ",
              subsequent_indent="  "))

# ---- Paging: ask for the next page until has_more is false -----

print("\n== Paging through open orders, 10 per page ==")
page = 1
seen = []
while page is not None:
    answer = find_orders("open", page=page, limit=10)
    seen += [item["id"] for item in answer["items"]]
    print(f"page {answer['page']}: {len(answer['items'])} items,"
          f" has_more={answer['has_more']}")
    page = answer["next_page"]
print("total seen:", len(seen))

# ---- Bad example 2: a write tool with no idempotency key -------

BAD_LEDGER = []  # every refund the bad tool ever made


def bad_refund(order_id, amount_cents):
    # BAD: no key. A retry after a timeout makes a second refund.
    BAD_LEDGER.append((order_id, amount_cents))
    return {"ok": True}


print("\n== A retry after a timeout, bad tool ==")
bad_refund("A102", 1000)  # the first call, and the reply is lost
bad_refund("A102", 1000)  # the model retries the same call
print("refunds made:", len(BAD_LEDGER))
total = sum(amount for _, amount in BAD_LEDGER)
print("money out:", total, "cents")

# ---- Good write tool: the same key gives the same answer -------

print("\n== The same retry, good tool with a key ==")
first = refund_order("A102", 1000, "refund-A102-1")
second = refund_order("A102", 1000, "refund-A102-1")
for label, res in [("first:", first), ("second:", second)]:
    flag = res["replayed"]
    print(label, res["refund_id"], "replayed:", flag)
print("money out:", REFUNDED["A102"], "cents")
