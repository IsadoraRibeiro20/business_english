"""Cost accounting (US-07). Prices are USD per 1M tokens.

Source: Anthropic pricing table (cached 2026-11). Re-check before relying on
it for budget decisions. ElevenLabs pricing depends on plan: VALIDAR.
"""

CLAUDE_PRICES_PER_MTOK: dict[str, tuple[float, float]] = {
    # model: (input, output)
    "claude-opus-5-5": (4.00, 20.00),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
}


def claude_cost_usd(model: str, input_tokens: int, output_tokens: int) -> float:
    try:
        inp, out = CLAUDE_PRICES_PER_MTOK[model]
    except KeyError as e:
        raise ValueError(f"No price configured for model {model!r}") from e
    return (input_tokens * inp + output_tokens * out) / 1_000_000
