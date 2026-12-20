import anthropic

def rewrite(question, cfg):
    """One cheap LLM call -> the original question + up to 3 better search queries."""
    tool = {"name": "queries", "description": "Search queries",
            "input_schema": {"type": "object", "required": ["queries"],
                             "properties": {"queries": {"type": "array", "items": {"type": "string"}}}}}
    r = anthropic.Anthropic().messages.create(
        model=cfg.llm_small, max_tokens=300, tools=[tool], tool_choice={"type": "tool", "name": "queries"},
        messages=[{"role": "user", "content":
                   "Write 1-3 short search queries to find the answer to this question in a code repository. "
                   f"Use likely identifiers and keywords.\n\nQuestion: {question}"}])
    qs = next(b.input["queries"] for b in r.content if b.type == "tool_use")
    return [question] + [q for q in qs if q != question][:3]