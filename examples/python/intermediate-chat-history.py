# A chat history: a class that keeps the messages
# of one chat in order, like a notebook.

from dataclasses import dataclass
from typing import Optional, Union


# A dataclass is a short way to write a class that
# only holds data. Python writes __init__ for us.
@dataclass
class Message:
    role: str       # "system", "user" or "assistant"
    content: str    # the words of the message


class ChatHistory:
    # A class groups data (self.messages) with the
    # functions that work on that data (methods).

    def __init__(self, title: str) -> None:
        self.title = title
        self.messages: list[Message] = []

    def add(self, role: str, content: str) -> None:
        # Put one new message at the end of the list.
        self.messages.append(Message(role, content))

    def last_from(self, role: str) -> Optional[Message]:
        # Look from the end. Return the first message
        # with this role, or None if there is none.
        for message in reversed(self.messages):
            if message.role == role:
                return message
        return None

    def recent(self, count: int) -> list[Message]:
        # The last few messages, still in order.
        return self.messages[-count:]

    def __len__(self) -> int:
        # Lets us write len(history).
        return len(self.messages)


def cost_label(tokens: Union[int, str]) -> str:
    # The token count is a number, or the word "unknown".
    if isinstance(tokens, str):
        return f"tokens: {tokens}"
    return f"tokens: {tokens:,}"


def main() -> None:
    history = ChatHistory("Support chat, order 1042")
    history.add("system", "You help customers of a shoe shop.")
    history.add("user", "Where is my order?")
    history.add("assistant", "It left our warehouse yesterday.")
    history.add("user", "Thanks. Can I change the address?")

    print(history.title)
    print("messages:", len(history))

    last = history.last_from("user")
    if last is not None:
        print("last user message:", last.content)

    print("last 2 messages:")
    for message in history.recent(2):
        print(f"  {message.role}: {message.content}")

    print(cost_label(1234))
    print(cost_label("unknown"))
    print(history.messages[0])


# This check means: run main() only when this file
# is started directly. If another file imports it,
# main() does not run by itself.
if __name__ == "__main__":
    main()
