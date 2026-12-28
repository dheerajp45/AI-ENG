from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.testclient import TestClient

app = FastAPI()


class ConnectionManager:
    # Keeps track of all open WebSocket connections.
    def __init__(self) -> None:
        self.active: list[WebSocket] = []

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self.active.append(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        if websocket in self.active:
            self.active.remove(websocket)

    async def broadcast(self, message: str) -> None:
        # Send to every client; drop any that fail to receive.
        for conn in list(self.active):
            try:
                await conn.send_text(message)
            except Exception:
                self.disconnect(conn)


manager = ConnectionManager()


@app.websocket("/ws/{user}")
async def chat_room(websocket: WebSocket, user: str):
    await manager.connect(websocket)
    try:
        while True:
            text = await websocket.receive_text()
            await manager.broadcast(f"{user}: {text}")
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        await manager.broadcast(f"{user} left the room")


if __name__ == "__main__":
    client = TestClient(app)
    with client.websocket_connect("/ws/ada") as ws_ada:
        with client.websocket_connect("/ws/bob") as ws_bob:
            ws_ada.send_text("hi everyone")
            print("Ada sees:", ws_ada.receive_text())
            print("Bob sees:", ws_bob.receive_text())
        # Bob's "with" block ended, so Bob disconnected.
        print("Ada sees:", ws_ada.receive_text())
