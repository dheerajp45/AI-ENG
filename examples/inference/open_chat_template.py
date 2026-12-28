"""Format a chat conversation with a model's chat template."""


def apply_made_up_template(
    messages: list[dict[str, str]],
    add_generation_prompt: bool = True,
) -> str:
    """Turn role/content dicts into one prompt string.

    This uses a made-up <|role|> format to show how chat templates
    work. Real models store templates in tokenizer_config.json or
    a chat_template.jinja file.
    """
    parts: list[str] = []
    for msg in messages:
        role = msg["role"]
        content = msg["content"]
        parts.append(f"<|{role}|>\n{content}<|end|>")

    if add_generation_prompt:
        # Tell the model it is now the assistant's turn to write.
        parts.append("<|assistant|>")

    return "\n".join(parts)


if __name__ == "__main__":
    conversation = [
        {"role": "system", "content": "Reply in one short line."},
        {"role": "user", "content": "What is a GGUF file?"},
    ]
    prompt = apply_made_up_template(conversation)
    print(prompt)
