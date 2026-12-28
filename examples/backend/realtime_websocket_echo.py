from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.testclient import TestClient

app = FastAPI()
events: list[str] = []


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    # Accept the handshake to open the two-way channel.
    await websocket.accept()
    events.append("server: client connected")
    try:
        while True:
            # Wait for the next text message from the client.
            data = await websocket.receive_text()
            await websocket.send_text(f"Echo: {data}")
    except WebSocketDisconnect:
        # Runs when the client closes the connection.
        events.append("server: client disconnected cleanly")


if __name__ == "__main__":
    client = TestClient(app)
    with client.websocket_connect("/ws") as ws:
        ws.send_text("hello")
        print("Client got:", ws.receive_text())
        ws.send_text("how are you?")
        print("Client got:", ws.receive_text())

    # Exiting the "with" block closed the socket.
    for item in events:
        print(item)
