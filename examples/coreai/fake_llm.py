# A fake AI provider, so the lesson examples run with no key,
# no internet and no cost. The real SDKs (openai, anthropic)
# send their requests here instead of to the provider.
#
# You do not need to read this file to follow the lessons.
# In real code you write `client = OpenAI()` and nothing else.
import json

import httpx
import openai

# anthropic is imported only inside anthropic_client(), so the
# OpenAI examples need: pip install openai httpx

# Not a real key. The SDK wants some text here, and the fake
# server never checks it. Real keys come from env variables.
FAKE_KEY = "offline-demo-not-a-real-key"


def _json(status, body, headers=None):
    return httpx.Response(status, json=body, headers=headers)


# ---------- replies in the OpenAI Responses API shape ----------

def text_reply(text, input_tokens=20, output_tokens=None):
    # A normal answer: one message with one piece of text.
    if output_tokens is None:
        output_tokens = max(1, len(text.split()))
    return {
        "id": "resp_demo",
        "object": "response",
        "created_at": 0,
        "model": "demo-model",
        "status": "completed",
        "output": [{
            "type": "message",
            "id": "msg_demo",
            "role": "assistant",
            "status": "completed",
            "content": [{
                "type": "output_text",
                "text": text,
                "annotations": [],
            }],
        }],
        "usage": {
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": input_tokens + output_tokens,
        },
    }


def tool_call_reply(calls, input_tokens=40, output_tokens=15):
    # The model asks us to run tools. `calls` is a list of
    # (call_id, tool_name, arguments_dict).
    output = []
    for call_id, name, args in calls:
        output.append({
            "type": "function_call",
            "id": "fc_" + call_id,
            "call_id": call_id,
            "name": name,
            "arguments": json.dumps(args),
            "status": "completed",
        })
    body = text_reply("", input_tokens, output_tokens)
    body["output"] = output
    return body


def error_reply(status, message, retry_after=None):
    # An error from the provider, such as 429 or 500.
    headers = {}
    if retry_after is not None:
        headers["retry-after"] = str(retry_after)
    body = {"error": {"message": message, "type": "demo_error"}}
    return ("error", status, body, headers)


def stream_events(chunks, input_tokens=20):
    # A streamed answer, as server-sent events: one small
    # piece of text per event, then a final "completed" event.
    lines = []
    for n, chunk in enumerate(chunks):
        event = {
            "type": "response.output_text.delta",
            "item_id": "msg_demo",
            "output_index": 0,
            "content_index": 0,
            "delta": chunk,
            "sequence_number": n,
        }
        lines.append("event: " + event["type"])
        lines.append("data: " + json.dumps(event))
        lines.append("")
    done = {
        "type": "response.completed",
        "sequence_number": len(chunks),
        "response": text_reply(
            "".join(chunks), input_tokens, len(chunks)
        ),
    }
    lines.append("event: response.completed")
    lines.append("data: " + json.dumps(done))
    lines.append("")
    return ("stream", "\n".join(lines) + "\n")


# ---------- replies in the Anthropic Messages API shape ----------

def claude_reply(text, input_tokens=20, output_tokens=None):
    if output_tokens is None:
        output_tokens = max(1, len(text.split()))
    return {
        "id": "msg_demo",
        "type": "message",
        "role": "assistant",
        "model": "demo-model",
        "content": [{"type": "text", "text": text}],
        "stop_reason": "end_turn",
        "stop_sequence": None,
        "usage": {
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
        },
    }


def claude_tool_reply(call_id, name, args):
    body = claude_reply("", 40, 15)
    body["content"] = [{
        "type": "tool_use", "id": call_id,
        "name": name, "input": args,
    }]
    body["stop_reason"] = "tool_use"
    return body


# ---------- the fake server ----------

class FakeServer:
    # `replies` is either a list (used in order, one per call)
    # or a function that gets the request body and returns a
    # reply. Every request body is saved in `self.requests`.
    def __init__(self, replies):
        self.replies = replies
        self.requests = []

    def handle(self, request):
        body = json.loads(request.content or b"{}")
        self.requests.append(body)
        if callable(self.replies):
            reply = self.replies(body)
        else:
            reply = self.replies[len(self.requests) - 1]
        if isinstance(reply, tuple) and reply[0] == "error":
            _, status, err, headers = reply
            return _json(status, err, headers)
        if isinstance(reply, tuple) and reply[0] == "stream":
            return httpx.Response(
                200,
                content=reply[1].encode("utf-8"),
                headers={"content-type": "text/event-stream"},
            )
        return _json(200, reply)


    def handle_v2(self, request):
        # The same, for the anthropic SDK's httpx2 package.
        import httpx2
        reply = self.handle(request)
        return httpx2.Response(
            reply.status_code,
            content=reply.content,
            headers=dict(reply.headers),
        )


def openai_client(server, max_retries=0):
    # An OpenAI client that talks to our fake server.
    return openai.OpenAI(
        api_key=FAKE_KEY,
        base_url="https://fake-provider.local/v1",
        max_retries=max_retries,
        http_client=httpx.Client(
            transport=httpx.MockTransport(server.handle)
        ),
    )


def anthropic_client(server, max_retries=0):
    # An Anthropic client that talks to our fake server.
    # Needs: pip install anthropic
    import anthropic
    import httpx2  # the anthropic SDK uses this newer httpx
    return anthropic.Anthropic(
        api_key=FAKE_KEY,
        base_url="https://fake-provider.local",
        max_retries=max_retries,
        http_client=httpx2.Client(
            transport=httpx2.MockTransport(server.handle_v2)
        ),
    )
