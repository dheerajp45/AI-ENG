# Map an AI app's security controls to the OWASP Top 10
# for LLM Applications (2026) and print an audit report.

OWASP_LLM_TOP_10 = [
    ("LLM01", "Prompt Injection", "dual_llm_or_isolation"),
    ("LLM02", "Sensitive Info Disclosure", "no_secrets_in_ctx"),
    ("LLM03", "Excessive Agency", "human_gate_writes"),
    ("LLM04", "Supply Chain", "pinned_dependencies"),
    ("LLM05", "Data and Model Poisoning", "trusted_rag_sources"),
    ("LLM06", "Unbounded Consumption", "max_tokens_and_quotas"),
    ("LLM07", "Misinformation", "grounding_and_evals"),
    ("LLM08", "Hidden Context Exposure", "no_secrets_in_prompt"),
    ("LLM09", "Vector & Embedding Weaknesses", "tenant_acl_filter"),
    ("LLM10", "Improper Output Handling", "output_filter_active"),
]


def run_audit(app_name, controls):
    print(f"Security audit for: {app_name}")
    print("-" * 58)
    passed = 0
    for code, name, key in OWASP_LLM_TOP_10:
        ok = bool(controls.get(key, False))
        status = "PASS" if ok else "FAIL"
        if ok:
            passed += 1
        print(f"[{status}] {code} {name:<34} ({key})")
    print("-" * 58)
    total = len(OWASP_LLM_TOP_10)
    print(f"Score: {passed}/{total} controls active\n")


# Compare a rushed prototype against our hardened assistant.
prototype_controls = {
    "dual_llm_or_isolation": False,
    "no_secrets_in_ctx": False,
    "pinned_dependencies": True,
    "trusted_rag_sources": False,
    "output_filter_active": False,
    "human_gate_writes": False,
    "no_secrets_in_prompt": True,
    "tenant_acl_filter": False,
    "grounding_and_evals": False,
    "max_tokens_and_quotas": False,
}

hardened_controls = {
    "dual_llm_or_isolation": True,
    "no_secrets_in_ctx": True,
    "pinned_dependencies": True,
    "trusted_rag_sources": True,
    "output_filter_active": True,
    "human_gate_writes": True,
    "no_secrets_in_prompt": True,
    "tenant_acl_filter": True,
    "grounding_and_evals": True,
    "max_tokens_and_quotas": True,
}

run_audit("rushed_prototype", prototype_controls)
run_audit("hardened_email_assistant", hardened_controls)
