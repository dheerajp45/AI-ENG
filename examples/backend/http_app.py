# Example 2: A tiny FastAPI app, the server side of an API.
# It keeps items in a plain dict, so no database is needed.
from fastapi import FastAPI, HTTPException, status
from fastapi.testclient import TestClient
from pydantic import BaseModel

app = FastAPI(title="Tiny Shop API")

# A pretend database: item id -> name and price.
ITEMS: dict[int, dict] = {1: {"name": "Coffee", "price": 2.5}}

# The text sent with a "404 Not Found" reply about an item.
NOT_FOUND = "Item not found"


class ItemIn(BaseModel):
    # The fields the client must send. Pydantic checks each one.
    name: str
    price: float


@app.get("/items")
def list_items(limit: int = 10) -> list[dict]:
    # limit is not in the path, so FastAPI reads it from ?limit=
    found = [{"id": key, **value} for key, value in ITEMS.items()]
    return found[:limit]


@app.get("/items/{item_id}")
def read_item(item_id: int) -> dict:
    # item_id comes from the path: /items/1 gives 1.
    if item_id not in ITEMS:
        raise HTTPException(status_code=404, detail=NOT_FOUND)
    return {"id": item_id, **ITEMS[item_id]}


@app.post("/items", status_code=status.HTTP_201_CREATED)
def create_item(item: ItemIn) -> dict:
    # POST adds a new item. Each call makes one more.
    new_id = max(ITEMS) + 1
    ITEMS[new_id] = item.model_dump()
    return {"id": new_id, **ITEMS[new_id]}


@app.put("/items/{item_id}")
def replace_item(item_id: int, item: ItemIn) -> dict:
    # PUT sets the item to exactly this value. Sending it twice
    # leaves the same result as sending it once.
    ITEMS[item_id] = item.model_dump()
    return {"id": item_id, **ITEMS[item_id]}


@app.delete("/items/{item_id}", status_code=204)
def delete_item(item_id: int) -> None:
    if item_id not in ITEMS:
        raise HTTPException(status_code=404, detail=NOT_FOUND)
    del ITEMS[item_id]


if __name__ == "__main__":
    # TestClient calls the app in memory. No server is started.
    client = TestClient(app)

    reply = client.get("/items/1")
    print("GET /items/1 ->", reply.status_code, reply.json())

    reply = client.get("/items/99")
    print("GET /items/99 ->", reply.status_code, reply.json())

    reply = client.get("/items", params={"limit": 1})
    print("GET /items?limit=1 ->", reply.status_code, reply.json())

    tea = {"name": "Tea", "price": 1.5}
    reply = client.post("/items", json=tea)
    print("POST /items ->", reply.status_code, reply.json())

    # "abc" is not a number, so FastAPI replies 422.
    milk = {"name": "Milk", "price": "abc"}
    reply = client.post("/items", json=milk)
    print("bad price ->", reply.status_code)
    print("problem at:", reply.json()["detail"][0]["loc"])

    reply = client.delete("/items/2")
    body = repr(reply.content)
    print("DELETE /items/2 ->", reply.status_code, body)
