# Toy KV-cache allocator comparing contiguous memory vs
# paged blocks (like vLLM's PagedAttention).
import math

TOTAL_SLOTS = 64
BLOCK_SIZE = 4
TOTAL_BLOCKS = TOTAL_SLOTS // BLOCK_SIZE
MAX_SEQ_LEN = 24  # Max context reserved up front per request

requests = [
    ("req-1", 5),
    ("req-2", 9),
    ("req-3", 3),
    ("req-4", 11),
]


def contiguous_alloc(reqs):
    # Each request reserves a contiguous slice of MAX_SEQ_LEN.
    free = TOTAL_SLOTS
    admitted = []
    used_tokens = 0
    for name, tokens in reqs:
        if free >= MAX_SEQ_LEN:
            free -= MAX_SEQ_LEN
            admitted.append((name, tokens))
            used_tokens += tokens
    reserved = len(admitted) * MAX_SEQ_LEN
    wasted_internal = reserved - used_tokens
    wasted_external = free  # Too small for another MAX_SEQ_LEN
    return admitted, used_tokens, wasted_internal, wasted_external


def paged_alloc(reqs):
    # Each request gets fixed-size blocks only as needed.
    free_blocks = list(range(TOTAL_BLOCKS))
    table = {}
    used_tokens = 0
    allocated_slots = 0
    for name, tokens in reqs:
        needed = math.ceil(tokens / BLOCK_SIZE)
        if len(free_blocks) >= needed:
            blocks = [free_blocks.pop(0) for _ in range(needed)]
            table[name] = blocks
            used_tokens += tokens
            allocated_slots += needed * BLOCK_SIZE
    wasted_internal = allocated_slots - used_tokens
    return table, used_tokens, wasted_internal, len(free_blocks)


c_adm, c_used, c_int, c_ext = contiguous_alloc(requests)
p_tab, p_used, p_int, p_free = paged_alloc(requests)

print("GPU KV pool:", TOTAL_SLOTS, "token slots")
print("Max context per request:", MAX_SEQ_LEN, "tokens")
print()
print("Contiguous allocation:")
print("  Admitted:", len(c_adm), "of", len(requests), "requests")
print("  Used tokens:", c_used)
print("  Wasted (reserved unused):", c_int, "slots")
print("  Wasted (leftover gap):", c_ext, "slots")
print()
print("Paged allocation (block size =", BLOCK_SIZE, "tokens):")
print("  Admitted:", len(p_tab), "of", len(requests), "requests")
for name, blocks in p_tab.items():
    print("   ", name, "-> blocks", blocks)
print("  Used tokens:", p_used)
print("  Wasted (last-block slack):", p_int, "slots")
print(f"  Free blocks left: {p_free} ({p_free * BLOCK_SIZE} slots)")
