# Estimate how many input tokens one picture costs.
# No model is called here. This is only arithmetic, so it needs
# no key and no internet.
import math

# Example numbers only. Check the pricing page for real prices.
EXAMPLE_PRICE_PER_MILLION_TOKENS = 2.00  # dollars, input tokens


def openai_image_tokens(width, height, multiplier,
                        patch_budget=None):
    # Follows OpenAI's documented patch method.
    # A patch is a 32 by 32 pixel square that covers the image.
    patches = math.ceil(width / 32) * math.ceil(height / 32)

    # Too many patches? Shrink the picture to fit the budget.
    if patch_budget is not None and patches > patch_budget:
        shrink = math.sqrt(
            (32 ** 2 * patch_budget) / (width * height)
        )
        fit_w = width * shrink / 32
        fit_h = height * shrink / 32
        adjust = shrink * min(
            math.floor(fit_w) / fit_w,
            math.floor(fit_h) / fit_h,
        )
        # Round the new size down to whole pixels, then count again.
        width = math.floor(width * adjust)
        height = math.floor(height * adjust)
        patches = math.ceil(width / 32) * math.ceil(height / 32)

    # Some models multiply the patch count by a number.
    return patches, math.ceil(patches * multiplier)


def anthropic_image_tokens(width, height):
    # Claude counts 28 by 28 pixel blocks instead.
    return math.ceil(width / 28) * math.ceil(height / 28)


print("OpenAI, multiplier 1.2, no budget:")
for size in [(1024, 1024), (512, 512)]:
    patches, tokens = openai_image_tokens(*size, multiplier=1.2)
    cost = tokens / 1_000_000 * EXAMPLE_PRICE_PER_MILLION_TOKENS
    print(size, "patches:", patches, "tokens:", tokens,
          "cost: $%.5f" % cost)

print("OpenAI, multiplier 1.2, budget 2500 patches:")
for size in [(4000, 3000), (1600, 900)]:
    patches, tokens = openai_image_tokens(
        *size, multiplier=1.2, patch_budget=2500)
    print(size, "patches:", patches, "tokens:", tokens)

print("Anthropic, 28 by 28 blocks:")
for size in [(1000, 750), (1568, 1568)]:
    print(size, "tokens:", anthropic_image_tokens(*size))

# Ten thousand requests a day, each with one 1024 by 1024 picture:
daily = openai_image_tokens(1024, 1024, multiplier=1.2)[1] * 10000
print("Picture tokens per day at 10,000 requests:", daily)
