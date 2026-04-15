# agent-cost-cli

[![PyPI version](https://img.shields.io/pypi/v/agent-cost-cli.svg?color=blue)](https://pypi.org/project/agent-cost-cli/)
[![Python version](https://img.shields.io/pypi/pyversions/agent-cost-cli.svg)](https://pypi.org/project/agent-cost-cli/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

> **Stop guessing what your AI agents cost. Get an answer in 5 seconds.**

A zero-dependency Python CLI that calculates LLM API costs for AI agent workloads. Plug in a model, a token budget, and an agent count — get daily, per-agent, and monthly projections without opening a spreadsheet.

## Install

```bash
pip install agent-cost-cli

# optional: pretty colored tables
pip install 'agent-cost-cli[rich]'
```

## Usage

### 1. Single model

```bash
$ agent-cost gpt-4o --tokens 1m --agents 5
```

```
                  GPT-4o (OpenAI)
┌──────────────────────────────┬────────────────┐
│ Tokens / agent / day         │           1.0M │
│ Agents                       │              5 │
│ Input / output split         │      70% / 30% │
│                              │                │
│ Input tokens  (fleet/day)    │           3.5M │
│ Output tokens (fleet/day)    │           1.5M │
│                              │                │
│ Input cost  (daily)          │          $8.75 │
│ Output cost (daily)          │         $15.00 │
│ Total daily cost             │         $23.75 │
│ Cost / agent / day           │          $4.75 │
│ Monthly projection           │        $522.50 │
└──────────────────────────────┴────────────────┘
  Assumptions: 8hr active/day, 22 working days/month.
```

### 2. With request-count for per-call math

```bash
$ agent-cost claude-sonnet-4-5 --tokens 500k --agents 3 --requests 1000
```

```
           Claude Sonnet 4.5 (Anthropic)
┌──────────────────────────────┬────────────────┐
│ Tokens / agent / day         │         500.0K │
│ Agents                       │              3 │
│ Requests / agent / day       │          1,000 │
│ Input / output split         │      70% / 30% │
│                              │                │
│ Input cost  (daily)          │          $3.15 │
│ Output cost (daily)          │          $6.75 │
│ Total daily cost             │          $9.90 │
│ Cost / agent / day           │          $3.30 │
│ Cost / request               │        $0.0033 │
│ Monthly projection           │        $217.80 │
└──────────────────────────────┴────────────────┘
```

### 3. Compare models side by side

```bash
$ agent-cost --compare gpt-4o claude-sonnet-4-5 claude-haiku-4-5 gemini-1-5-flash llama-3-70b \
    --tokens 1m --agents 5
```

```
                                Model comparison
┌──────────────────────┬───────────┬──────────────┬───────────────┬─────────┬───────────────┬──────────┐
│ Model                │ Provider  │ Input $/Mtok │ Output $/Mtok │ Daily $ │ Per agent/day │  Monthly │
├──────────────────────┼───────────┼──────────────┼───────────────┼─────────┼───────────────┼──────────┤
│ Gemini 1.5 Flash     │ Google    │       $0.075 │        $0.300 │  $0.712 │        $0.142 │   $15.67 │ ← cheapest
│ Llama 3 70B          │ Groq      │        $0.59 │         $0.79 │   $3.25 │        $0.650 │   $71.50 │
│ Claude Haiku 4.5     │ Anthropic │        $1.00 │         $5.00 │  $11.00 │         $2.20 │  $242.00 │
│ GPT-4o               │ OpenAI    │        $2.50 │        $10.00 │  $23.75 │         $4.75 │  $522.50 │
│ Claude Sonnet 4.5    │ Anthropic │        $3.00 │        $15.00 │  $33.00 │         $6.60 │  $726.00 │
└──────────────────────┴───────────┴──────────────┴───────────────┴─────────┴───────────────┴──────────┘
  Cheapest row highlighted. Assumes 8hr/day, 22 days/month.
```

### 4. Machine-readable output

```bash
$ agent-cost gpt-4o --tokens 1m --agents 5 --json
```

```json
{
  "model_key": "gpt-4o",
  "model_name": "GPT-4o",
  "provider": "OpenAI",
  "tokens_per_agent_per_day": 1000000,
  "agents": 5,
  "input_tokens_total": 3500000,
  "output_tokens_total": 1500000,
  "input_cost": 8.75,
  "output_cost": 15.0,
  "total_cost": 23.75,
  "cost_per_agent_per_day": 4.75,
  "monthly_projection": 522.5
}
```

## Supported models

| Model                | Provider   | Input $/Mtok | Output $/Mtok | Context  |
|----------------------|------------|-------------:|--------------:|---------:|
| GPT-4o               | OpenAI     |        $2.50 |        $10.00 |     128K |
| GPT-4o mini          | OpenAI     |        $0.15 |         $0.60 |     128K |
| GPT-4 Turbo          | OpenAI     |       $10.00 |        $30.00 |     128K |
| Claude Opus 4        | Anthropic  |       $15.00 |        $75.00 |     200K |
| Claude Sonnet 4.5    | Anthropic  |        $3.00 |        $15.00 |     200K |
| Claude Haiku 4.5     | Anthropic  |        $1.00 |         $5.00 |     200K |
| Claude 3.5 Sonnet    | Anthropic  |        $3.00 |        $15.00 |     200K |
| Claude 3.5 Haiku     | Anthropic  |        $0.80 |         $4.00 |     200K |
| Claude 3 Opus        | Anthropic  |       $15.00 |        $75.00 |     200K |
| Gemini 1.5 Pro       | Google     |        $1.25 |         $5.00 |       2M |
| Gemini 1.5 Flash     | Google     |        $0.08 |         $0.30 |       1M |
| Llama 3 70B          | Groq       |        $0.59 |         $0.79 |      8K  |
| Llama 3 8B           | Groq       |        $0.05 |         $0.08 |      8K  |
| Mistral Large        | Mistral    |        $2.00 |         $6.00 |     128K |
| Mistral Small        | Mistral    |        $0.20 |         $0.60 |      32K |

Run `agent-cost --list-models` for the canonical list at any time. Prices are USD per 1M tokens and change without warning — PRs welcome.

## Options

```
agent-cost [MODEL] [--compare MODEL...] [options]

  --tokens        Tokens per agent per day (accepts '1m', '500k'). Default: 100k
  --agents        Number of concurrent agents. Default: 1
  --requests      Requests per agent per day (optional; enables cost-per-request)
  --input-ratio   Input-token share 0.0-1.0. Default: 0.70
  --compare       Compare 2+ models side by side
  --json          Machine-readable output
  --list-models   Print supported model table
  -V, --version   Print version
```

### Assumptions

- **8 active hours/day, 22 working days/month.** Agents don't run 24/7 in most real workloads — adjust your token budget if yours do.
- **70/30 input/output split.** Typical for tool-using agents (long context in, short calls out). Override with `--input-ratio`.
- **No prompt caching.** Real bills are often 30-50% lower if you cache system prompts. Treat this as an upper bound.

## Why we built this

> I'm a solo founder building a managed agent platform. Every time I sized a new customer workload I ended up in a spreadsheet comparing GPT-4o vs Sonnet vs Haiku for the hundredth time. I wanted a one-line CLI. Nothing out there did exactly this, so here it is.
> — Tijo

## Built by the team at [RapidClaw](https://rapidclaw.dev)

[RapidClaw](https://rapidclaw.dev) runs managed AI agent infrastructure — we deal with these cost questions every day. This CLI is a byproduct of that work, open-sourced because it's useful on its own.

## License

MIT. See [LICENSE](LICENSE).
