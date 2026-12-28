# Three tools you will meet in AI frameworks: a
# decorator, a generator and a with-block.

from contextlib import contextmanager
from functools import wraps
from typing import Any, Callable, Iterator, TypeVar

T = TypeVar("T")  # "whatever type the function returns"


def announce(func: Callable[..., T]) -> Callable[..., T]:
    # A decorator wraps a function to add extra steps.
    # The @ line below puts this wrapper around a function.
    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> T:
        print(f"start: {func.__name__}")
        result = func(*args, **kwargs)
        print(f"end: {func.__name__}")
        return result

    return wrapper


def stream_words(answer: str) -> Iterator[str]:
    # yield hands back one word, then pauses here.
    # The full list of words is never stored at once.
    for word in answer.split():
        yield word + " "


@contextmanager
def chat_session(name: str) -> Iterator[str]:
    # Code before yield runs when the with-block starts.
    # Code after yield runs when it ends, even on error.
    print(f"open {name}")
    try:
        yield name
    finally:
        print(f"close {name}")


@announce
def make_answer(question: str) -> str:
    # A fixed answer, so the output never changes.
    return "Your order will arrive on Friday."


answer = make_answer("When is my order coming?")
print("full answer:", answer)

pieces = stream_words(answer)
print("type:", type(pieces).__name__)
print("streamed:", end=" ")
for piece in pieces:
    print(piece, end="")
print()

with chat_session("order-1042") as session:
    print("working in", session)

names = ["user", "assistant", "user"]
texts = ["Hi", "Hello! How can I help?", "Where is my order?"]
for number, (role, text) in enumerate(zip(names, texts), start=1):
    print(f"{number}. {role}: {text}")
