"""
LLM pricing table (USD per 1M tokens).

Prices last reviewed: 2025-Q1. Providers change these without warning —
see each provider's pricing page for authoritative values.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ModelPricing:
    name: str
    provider: str
    input_per_mtok: float   # USD per 1,000,000 input tokens
    output_per_mtok: float  # USD per 1,000,000 output tokens
    context_window: int
    notes: str = ""


# Key: canonical CLI alias. Aliases go in ALIASES.
MODELS: dict[str, ModelPricing] = {
    # --- OpenAI ---
    "gpt-4o": ModelPricing(
        name="GPT-4o",
        provider="OpenAI",
        input_per_mtok=2.50,
        output_per_mtok=10.00,
        context_window=128_000,
    ),
    "gpt-4o-mini": ModelPricing(
        name="GPT-4o mini",
        provider="OpenAI",
        input_per_mtok=0.15,
        output_per_mtok=0.60,
        context_window=128_000,
    ),
    "gpt-4-turbo": ModelPricing(
        name="GPT-4 Turbo",
        provider="OpenAI",
        input_per_mtok=10.00,
        output_per_mtok=30.00,
        context_window=128_000,
    ),
    # --- Anthropic ---
    "claude-opus-4": ModelPricing(
        name="Claude Opus 4",
        provider="Anthropic",
        input_per_mtok=15.00,
        output_per_mtok=75.00,
        context_window=200_000,
    ),
    "claude-sonnet-4-5": ModelPricing(
        name="Claude Sonnet 4.5",
        provider="Anthropic",
        input_per_mtok=3.00,
        output_per_mtok=15.00,
        context_window=200_000,
    ),
    "claude-haiku-4-5": ModelPricing(
        name="Claude Haiku 4.5",
        provider="Anthropic",
        input_per_mtok=1.00,
        output_per_mtok=5.00,
        context_window=200_000,
    ),
    "claude-3-5-sonnet": ModelPricing(
        name="Claude 3.5 Sonnet",
        provider="Anthropic",
        input_per_mtok=3.00,
        output_per_mtok=15.00,
        context_window=200_000,
    ),
    "claude-3-5-haiku": ModelPricing(
        name="Claude 3.5 Haiku",
        provider="Anthropic",
        input_per_mtok=0.80,
        output_per_mtok=4.00,
        context_window=200_000,
    ),
    "claude-3-opus": ModelPricing(
        name="Claude 3 Opus",
        provider="Anthropic",
        input_per_mtok=15.00,
        output_per_mtok=75.00,
        context_window=200_000,
    ),
    # --- Google ---
    "gemini-1-5-pro": ModelPricing(
        name="Gemini 1.5 Pro",
        provider="Google",
        input_per_mtok=1.25,
        output_per_mtok=5.00,
        context_window=2_000_000,
        notes="Prompts >128k tokens: 2x input, 2x output",
    ),
    "gemini-1-5-flash": ModelPricing(
        name="Gemini 1.5 Flash",
        provider="Google",
        input_per_mtok=0.075,
        output_per_mtok=0.30,
        context_window=1_000_000,
    ),
    # --- Meta (via Groq) ---
    "llama-3-70b": ModelPricing(
        name="Llama 3 70B",
        provider="Groq",
        input_per_mtok=0.59,
        output_per_mtok=0.79,
        context_window=8_192,
    ),
    "llama-3-8b": ModelPricing(
        name="Llama 3 8B",
        provider="Groq",
        input_per_mtok=0.05,
        output_per_mtok=0.08,
        context_window=8_192,
    ),
    # --- Mistral ---
    "mistral-large": ModelPricing(
        name="Mistral Large",
        provider="Mistral",
        input_per_mtok=2.00,
        output_per_mtok=6.00,
        context_window=128_000,
    ),
    "mistral-small": ModelPricing(
        name="Mistral Small",
        provider="Mistral",
        input_per_mtok=0.20,
        output_per_mtok=0.60,
        context_window=32_000,
    ),
}

# User-friendly aliases → canonical key
ALIASES: dict[str, str] = {
    "4o": "gpt-4o",
    "4o-mini": "gpt-4o-mini",
    "gpt4o": "gpt-4o",
    "gpt4o-mini": "gpt-4o-mini",
    "sonnet": "claude-sonnet-4-5",
    "sonnet-4-5": "claude-sonnet-4-5",
    "sonnet-4.5": "claude-sonnet-4-5",
    "claude-sonnet-4.5": "claude-sonnet-4-5",
    "haiku": "claude-haiku-4-5",
    "haiku-4-5": "claude-haiku-4-5",
    "opus": "claude-opus-4",
    "opus-4": "claude-opus-4",
    "3.5-sonnet": "claude-3-5-sonnet",
    "3.5-haiku": "claude-3-5-haiku",
    "gemini-pro": "gemini-1-5-pro",
    "gemini-flash": "gemini-1-5-flash",
    "llama-70b": "llama-3-70b",
    "llama-8b": "llama-3-8b",
}


def resolve(name: str) -> ModelPricing:
    """Resolve a user-provided model name to a ModelPricing entry."""
    key = name.lower().strip()
    if key in MODELS:
        return MODELS[key]
    if key in ALIASES:
        return MODELS[ALIASES[key]]
    raise KeyError(name)


def all_models() -> list[ModelPricing]:
    return list(MODELS.values())
