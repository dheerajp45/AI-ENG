# Example 3: Why idempotency matters when a request is retried.
# A retry sends the same request again, after a failure or
# a timeout. Here we use the tiny app from http_app.py.
import httpx
from fastapi.testclient import TestClient

from http_app import ITEMS, app

client = TestClient(app)

# Part A: sending the same PUT twice changes nothing new.
print("items before:", len(ITEMS))
for _ in range(2):
    client.put("/items/1", json={"name": "Coffee", "price": 3.0})
print("after PUT twice, items:", len(ITEMS))
print("price now:", ITEMS[1]["price"])

# Part B: sending the same POST twice makes two items.
for _ in range(2):
    client.post("/items", json={"name": "Juice", "price": 2.0})
print("after POST twice, items:", len(ITEMS))


# Requests that are safe to send twice. POST is not one.
SAFE_TO_REPEAT = {"GET", "PUT", "DELETE"}


def send_with_retry(http, method, path, attempts=3):
    # Try again only when the server is busy (429) or broken (5xx),
    # and only for requests that are safe to repeat.
    # Other 4xx replies mean the request itself was wrong.
    # Real code would also wait a little longer before each try.
    reply = http.request(method, path)
    if method not in SAFE_TO_REPEAT:
        return reply
    for attempt in range(1, attempts):
        if reply.status_code != 429 and reply.status_code < 500:
            break
        code = reply.status_code
        print(f"  attempt {attempt} got {code}, retrying")
        reply = http.request(method, path)
    return reply


# A fake server that is busy twice, then works.
busy_replies = iter([503, 503, 200])


def busy_then_ok(request: httpx.Request) -> httpx.Response:
    return httpx.Response(next(busy_replies), json={"ok": True})


flaky = httpx.Client(
    base_url="https://api.example.test",
    transport=httpx.MockTransport(busy_then_ok),
)
reply = send_with_retry(flaky, "GET", "/status")
print("final status:", reply.status_code, reply.json())

# A POST is never retried here, because it is not safe to repeat.
wrong = httpx.Client(
    base_url="https://api.example.test",
    transport=httpx.MockTransport(lambda r: httpx.Response(400)),
)
reply = send_with_retry(wrong, "POST", "/items")
print("POST returned without a retry:", reply.status_code)
