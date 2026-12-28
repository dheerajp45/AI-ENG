# A small MCP server with three order tools. It runs over stdio:
# a client starts this file as a child process and talks to it
# through standard input and standard output. No AI model is used
# here. Only the client side talks to a model.
from typing import Annotated, Literal

from mcp import types
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field

STATUSES = ("open", "shipped", "closed")
MAX_LIMIT = 20  # a hard cap on one page of results

# 45 fake orders, built the same way on every run, so the output
# is always the same.
CUSTOMERS = ["Ana", "Ben", "Chloe", "Dev", "Eli"]
ORDERS = []
for i in range(45):
    ORDERS.append({
        "id": f"A{100 + i}",
        "status": STATUSES[i % 3],
        "customer": CUSTOMERS[i % 5],
        "total_cents": 500 + (i * 731) % 9000,
        # A long history. Good tools leave it out of a list.
        "history": [f"event {n}: checked item" for n in range(12)],
    })

REFUNDS = {}   # idempotency key -> the first refund answer
REFUNDED = {}  # order id -> total refunded so far, in cents


def find_orders(status, page=1, limit=10):
    # Plain Python, so it is easy to test without MCP.
    # Each error says how to fix the call.
    if page < 1:
        raise ToolError("page must be 1 or more. Try page=1.")
    if not 1 <= limit <= MAX_LIMIT:
        raise ToolError(
            f"limit must be from 1 to {MAX_LIMIT}. Try limit=10, "
            "then ask for the next page."
        )
    matches = [o for o in ORDERS if o["status"] == status]
    start = (page - 1) * limit
    chunk = matches[start:start + limit]
    more = start + limit < len(matches)
    return {
        "items": [
            {"id": o["id"], "customer": o["customer"],
             "total_cents": o["total_cents"]}
            for o in chunk
        ],
        "page": page,
        "has_more": more,
        "next_page": page + 1 if more else None,
        "hint": "Call get_order with an id for full details.",
    }


def get_order(order_id):
    for order in ORDERS:
        if order["id"] == order_id:
            return order
    raise ToolError(
        f"No order with id {order_id!r}. Ids look like 'A100'. "
        "Call search_orders first to find a real id."
    )


def refund_order(order_id, amount_cents, idempotency_key):
    # The same key again gives back the first answer. The money
    # moves only once, even if the call is retried.
    if idempotency_key in REFUNDS:
        return {**REFUNDS[idempotency_key], "replayed": True}
    order = get_order(order_id)  # raises ToolError if unknown
    already = REFUNDED.get(order_id, 0)
    left = order["total_cents"] - already
    if not 1 <= amount_cents <= left:
        raise ToolError(
            f"amount_cents must be from 1 to {left} for order "
            f"{order_id}. Check the amount and try again."
        )
    REFUNDED[order_id] = already + amount_cents
    result = {
        "refund_id": f"R{len(REFUNDS) + 1}",
        "order_id": order_id,
        "amount_cents": amount_cents,
        "replayed": False,
    }
    REFUNDS[idempotency_key] = result
    return result


server = MCPServer(
    "orders",
    version="1.0",
    instructions="Tools for finding and refunding shop orders.",
    log_level=None,  # keep stdout clean for the MCP messages
)


@server.tool(annotations=types.ToolAnnotations(read_only_hint=True))
def search_orders(
    status: Annotated[
        Literal["open", "shipped", "closed"],
        Field(description="The order state to list."),
    ],
    page: Annotated[
        int, Field(description="Page number, starting at 1.")
    ] = 1,
    limit: Annotated[
        int, Field(description="Items per page, from 1 to 20.")
    ] = 10,
) -> dict:
    """List orders with one status, one page at a time.

    Returns ids and totals only. Use this to list orders. Use
    get_order when you already have an id.
    """
    return find_orders(status, page, limit)


# The tool is named get_order for the model. The Python function
# has another name, so it does not replace the get_order helper.
@server.tool(name="get_order",
             annotations=types.ToolAnnotations(read_only_hint=True))
def get_order_tool(
    order_id: Annotated[str, Field(description="An id like A100.")],
) -> dict:
    """Get the full details of one order, including its history."""
    return get_order(order_id)


@server.tool(name="refund_order", annotations=types.ToolAnnotations(
    read_only_hint=False,
    destructive_hint=True,
    idempotent_hint=True,
))
def refund_order_tool(
    order_id: Annotated[
        str, Field(description="The order to refund.")
    ],
    amount_cents: Annotated[
        int, Field(description="How much to refund, in cents.")
    ],
    idempotency_key: Annotated[
        str,
        Field(description="A unique text for this refund, such as "
              "refund-A100-1. Reuse it only to retry that refund."),
    ],
) -> dict:
    """Refund part or all of one order. This moves money."""
    return refund_order(order_id, amount_cents, idempotency_key)


if __name__ == "__main__":
    server.run()  # stdio: reads requests on stdin, writes on stdout
