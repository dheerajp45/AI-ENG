# Example 1: Calling a web API with httpx, with no internet.
# httpx is a Python library that sends HTTP requests.
# MockTransport swaps the real network for a fake server
# function. So this file runs on any computer, offline.
import json

import httpx


def fake_server(request: httpx.Request) -> httpx.Response:
    # This function plays the server. It reads each request
    # and picks a reply.
    path = request.url.path

    # The client sends its token in the Authorization header.
    # Without the right token, the reply is "401 Unauthorized".
    if request.headers.get("Authorization") != "Bearer secret-123":
        return httpx.Response(401, json={"detail": "Log in first"})

    if request.method == "GET" and path == "/items/1":
        return httpx.Response(200, json={"id": 1, "name": "Coffee"})

    if request.method == "GET" and path == "/items":
        # Query parameters sit after the "?" in the URL.
        limit = request.url.params.get("limit", "10")
        return httpx.Response(200, json={"shown": int(limit)})

    if request.method == "POST" and path == "/items":
        # The JSON body is the data the client wants to save.
        item = json.loads(request.content)
        return httpx.Response(201, json={"id": 2, **item})

    # Anything else is "404 Not Found".
    return httpx.Response(404, json={"detail": "No such page"})


# The client sends every request to this base address.
# The name ends in ".example", so it is never a real website.
client = httpx.Client(
    base_url="https://api.example.test",
    transport=httpx.MockTransport(fake_server),
    headers={"Authorization": "Bearer secret-123"},
)

# Step 1: a GET request reads one item.
reply = client.get("/items/1")
print("GET /items/1 ->", reply.status_code)
print("body:", reply.json())

# Step 2: query parameters, given as a dict.
# httpx builds the URL ...?limit=5 for us.
reply = client.get("/items", params={"limit": 5})
print("GET /items?limit=5 ->", reply.status_code, reply.json())

# Step 3: a POST request sends a JSON body to create something.
reply = client.post("/items", json={"name": "Tea", "price": 1.5})
print("POST /items ->", reply.status_code, reply.reason_phrase)
print("created:", reply.json())
print("content type:", reply.headers["content-type"])

# Step 4: no token means the server says "401".
bare = httpx.Client(
    base_url="https://api.example.test",
    transport=httpx.MockTransport(fake_server),
)
reply = bare.get("/items/1")
print("no token ->", reply.status_code)

# Step 5: a wrong address gives "404".
# raise_for_status() turns a 4xx or 5xx reply into an error.
reply = client.get("/nothing-here")
print("GET /nothing-here ->", reply.status_code)
try:
    reply.raise_for_status()
except httpx.HTTPStatusError as error:
    print("error caught for status:", error.response.status_code)
