# A self-quiz and system-design checklist printer for AI
# engineer interviews. Uses only the Python standard library.

CONCEPTS = [
    (
        "Tokens",
        "Models split text into small pieces called tokens, "
        "not whole words. You pay per input and output token, "
        "and output costs more because it is written one by one.",
    ),
    (
        "Context window",
        "The total tokens a model can read and write in one "
        "request. System rules, chat history, retrieved docs, "
        "and the reply must all fit inside this limit.",
    ),
    (
        "Embeddings",
        "Lists of numbers that represent the meaning of text. "
        "Texts with similar meaning sit close together, which "
        "lets code search by meaning instead of exact keywords.",
    ),
    (
        "RAG",
        "Retrieval-Augmented Generation: look up relevant "
        "chunks from your docs first, paste them into the "
        "prompt, and ask the model to answer using only them.",
    ),
    (
        "Agents",
        "A loop where an LLM picks the next action, runs a "
        "tool, reads the result, and repeats until the task "
        "is done or a step limit stops it.",
    ),
    (
        "Tool calling",
        "The model outputs a structured request naming a "
        "function and its arguments. Your code runs that "
        "function and sends the result back to the model.",
    ),
    (
        "Evals",
        "Automated tests for AI features. You run a fixed set "
        "of examples, score the outputs with code or a judge "
        "model, and catch regressions before shipping changes.",
    ),
]

DESIGN_STEPS = [
    ("1. Requirements", "Users, latency, budget, accuracy bar"),
    ("2. Architecture", "API, model choice, RAG/tools, cache"),
    ("3. Data", "Sources, chunking, permissions, fresh"),
    ("4. Eval", "Golden set, metrics, regression gate"),
    ("5. Scale", "Streaming, batching, routing, limits"),
    ("6. Risks", "Injection, fallbacks, PII, step caps"),
]


def print_quiz():
    print("=== 7 Core Concepts: Self-Quiz ===")
    for i, (name, answer) in enumerate(CONCEPTS, start=1):
        print(f"\n[{i}] Explain: {name}")
        print(f"Model answer: {answer}")


def print_design_checklist():
    print("\n=== 6-Step AI System-Design Checklist ===")
    for step, focus in DESIGN_STEPS:
        print(f"{step:<16} -> {focus}")


if __name__ == "__main__":
    print_quiz()
    print_design_checklist()
