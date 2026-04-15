"""CLI entrypoint for agent-cost."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass

from . import __version__
from .pricing import MODELS, ModelPricing, all_models, resolve

# --- Assumptions (documented so users can sanity-check) ---
# Agents run 8hr/day active, 22 working days/month.
# Input/output split defaults to 70/30 (typical agent workload:
# long context on input, shorter tool-call outputs).
HOURS_PER_DAY = 8
DAYS_PER_MONTH = 22
DEFAULT_INPUT_RATIO = 0.70


# ----------------------------- helpers -----------------------------


def parse_tokens(s: str) -> int:
    """Parse '1m', '500k', '2500', '1.5m' into an int."""
    s = s.strip().lower().replace(",", "").replace("_", "")
    mult = 1
    if s.endswith("k"):
        mult = 1_000
        s = s[:-1]
    elif s.endswith("m"):
        mult = 1_000_000
        s = s[:-1]
    elif s.endswith("b"):
        mult = 1_000_000_000
        s = s[:-1]
    return int(float(s) * mult)


def fmt_usd(x: float) -> str:
    if x < 0.01:
        return f"${x:.4f}"
    if x < 1:
        return f"${x:.3f}"
    if x < 100:
        return f"${x:.2f}"
    return f"${x:,.2f}"


def fmt_tokens(n: int) -> str:
    if n >= 1_000_000_000:
        return f"{n / 1_000_000_000:.1f}B"
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n / 1_000:.1f}K"
    return str(n)


# ----------------------------- calc -----------------------------


@dataclass
class CostBreakdown:
    model_key: str
    model_name: str
    provider: str
    tokens_per_agent_per_day: int
    agents: int
    requests_per_agent_per_day: int | None
    input_ratio: float
    input_tokens_total: int
    output_tokens_total: int
    input_cost: float
    output_cost: float
    total_cost: float
    cost_per_agent_per_day: float
    cost_per_request: float | None
    monthly_projection: float


def compute(
    model: ModelPricing,
    tokens_per_agent_per_day: int,
    agents: int,
    requests_per_agent_per_day: int | None = None,
    input_ratio: float = DEFAULT_INPUT_RATIO,
) -> CostBreakdown:
    """Calculate daily cost for the given workload, plus monthly projection.

    `--tokens` is interpreted as tokens per agent per day (total daily budget
    per agent). This matches how agent workloads are typically sized — you
    know each agent burns ~X tokens over an 8hr shift.
    """
    total_tokens = tokens_per_agent_per_day * agents
    input_tokens = int(total_tokens * input_ratio)
    output_tokens = total_tokens - input_tokens

    input_cost = (input_tokens / 1_000_000) * model.input_per_mtok
    output_cost = (output_tokens / 1_000_000) * model.output_per_mtok
    total = input_cost + output_cost

    cost_per_agent = total / agents if agents else 0.0
    monthly = total * DAYS_PER_MONTH

    cost_per_request: float | None = None
    if requests_per_agent_per_day and requests_per_agent_per_day > 0:
        total_requests = requests_per_agent_per_day * agents
        cost_per_request = total / total_requests if total_requests else 0.0

    model_key = next(k for k, v in MODELS.items() if v is model)

    return CostBreakdown(
        model_key=model_key,
        model_name=model.name,
        provider=model.provider,
        tokens_per_agent_per_day=tokens_per_agent_per_day,
        agents=agents,
        requests_per_agent_per_day=requests_per_agent_per_day,
        input_ratio=input_ratio,
        input_tokens_total=input_tokens,
        output_tokens_total=output_tokens,
        input_cost=input_cost,
        output_cost=output_cost,
        total_cost=total,
        cost_per_agent_per_day=cost_per_agent,
        cost_per_request=cost_per_request,
        monthly_projection=monthly,
    )


# ----------------------------- rendering -----------------------------


def _try_rich():
    try:
        from rich.console import Console
        from rich.table import Table
        return Console, Table
    except ImportError:
        return None, None


def render_single(b: CostBreakdown) -> None:
    Console, Table = _try_rich()
    if Console is None:
        _render_single_plain(b)
        return

    console = Console()
    table = Table(
        title=f"[bold]{b.model_name}[/bold] ([dim]{b.provider}[/dim])",
        show_header=False,
        title_style="bold cyan",
    )
    table.add_column("Metric", style="cyan")
    table.add_column("Value", justify="right")

    table.add_row("Tokens / agent / day", fmt_tokens(b.tokens_per_agent_per_day))
    table.add_row("Agents", f"{b.agents:,}")
    if b.requests_per_agent_per_day:
        table.add_row("Requests / agent / day", f"{b.requests_per_agent_per_day:,}")
    table.add_row("Input / output split",
                  f"{int(b.input_ratio*100)}% / {int((1-b.input_ratio)*100)}%")
    table.add_row("", "")
    table.add_row("Input tokens (fleet/day)", fmt_tokens(b.input_tokens_total))
    table.add_row("Output tokens (fleet/day)", fmt_tokens(b.output_tokens_total))
    table.add_row("", "")
    table.add_row("[yellow]Input cost (daily)[/yellow]", fmt_usd(b.input_cost))
    table.add_row("[yellow]Output cost (daily)[/yellow]", fmt_usd(b.output_cost))
    table.add_row("[bold green]Total daily cost[/bold green]",
                  f"[bold green]{fmt_usd(b.total_cost)}[/bold green]")
    table.add_row("Cost / agent / day", fmt_usd(b.cost_per_agent_per_day))
    if b.cost_per_request is not None:
        table.add_row("Cost / request", fmt_usd(b.cost_per_request))
    table.add_row("[bold magenta]Monthly projection[/bold magenta]",
                  f"[bold magenta]{fmt_usd(b.monthly_projection)}[/bold magenta]")
    console.print(table)
    console.print(
        f"[dim]Assumptions: {HOURS_PER_DAY}hr active/day, "
        f"{DAYS_PER_MONTH} working days/month.[/dim]"
    )


def _render_single_plain(b: CostBreakdown) -> None:
    print(f"\n{b.model_name} ({b.provider})")
    print("=" * 50)
    print(f"  Tokens / agent / day:    {fmt_tokens(b.tokens_per_agent_per_day)}")
    print(f"  Agents:                  {b.agents:,}")
    if b.requests_per_agent_per_day:
        print(f"  Requests / agent / day:  {b.requests_per_agent_per_day:,}")
    print(f"  Input/output split:      "
          f"{int(b.input_ratio*100)}% / {int((1-b.input_ratio)*100)}%")
    print()
    print(f"  Input cost (daily):      {fmt_usd(b.input_cost)}")
    print(f"  Output cost (daily):     {fmt_usd(b.output_cost)}")
    print(f"  Total daily cost:        {fmt_usd(b.total_cost)}")
    print(f"  Cost / agent / day:      {fmt_usd(b.cost_per_agent_per_day)}")
    if b.cost_per_request is not None:
        print(f"  Cost / request:          {fmt_usd(b.cost_per_request)}")
    print(f"  Monthly projection:      {fmt_usd(b.monthly_projection)}")
    print(f"\n  Assumptions: {HOURS_PER_DAY}hr active/day, "
          f"{DAYS_PER_MONTH} working days/month.")


def render_compare(breakdowns: list[CostBreakdown]) -> None:
    Console, Table = _try_rich()
    if Console is None:
        _render_compare_plain(breakdowns)
        return

    console = Console()
    table = Table(title="[bold]Model comparison[/bold]", title_style="bold cyan")
    table.add_column("Model", style="cyan", no_wrap=True)
    table.add_column("Provider", style="dim")
    table.add_column("Input $/Mtok", justify="right")
    table.add_column("Output $/Mtok", justify="right")
    table.add_column("Daily $", justify="right", style="yellow")
    table.add_column("Per agent / day", justify="right")
    table.add_column("Monthly", justify="right", style="bold green")

    cheapest = min(b.total_cost for b in breakdowns)
    for b in sorted(breakdowns, key=lambda x: x.total_cost):
        model = MODELS[b.model_key]
        row_style = "bold green" if b.total_cost == cheapest else None
        table.add_row(
            b.model_name,
            b.provider,
            fmt_usd(model.input_per_mtok),
            fmt_usd(model.output_per_mtok),
            fmt_usd(b.total_cost),
            fmt_usd(b.cost_per_agent_per_day),
            fmt_usd(b.monthly_projection),
            style=row_style,
        )
    console.print(table)
    console.print("[dim]Cheapest row highlighted. "
                  f"Assumes {HOURS_PER_DAY}hr/day, "
                  f"{DAYS_PER_MONTH} days/month.[/dim]")


def _render_compare_plain(breakdowns: list[CostBreakdown]) -> None:
    print(f"\n{'Model':<22}{'Provider':<12}{'Daily':>12}"
          f"{'Per agent':>14}{'Monthly':>14}")
    print("-" * 74)
    for b in sorted(breakdowns, key=lambda x: x.total_cost):
        print(f"{b.model_name:<22}{b.provider:<12}"
              f"{fmt_usd(b.total_cost):>12}"
              f"{fmt_usd(b.cost_per_agent_per_day):>14}"
              f"{fmt_usd(b.monthly_projection):>14}")


# ----------------------------- CLI -----------------------------


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="agent-cost",
        description="Calculate LLM API costs for AI agent workloads.",
    )
    p.add_argument("model", nargs="?",
                   help="Model name (e.g. gpt-4o, claude-sonnet-4-5). "
                        "Run with --list-models to see all options.")
    p.add_argument("--compare", nargs="+", metavar="MODEL",
                   help="Compare multiple models side by side")
    p.add_argument("--tokens", default="100k",
                   help="Tokens per agent per day. Accepts '1m', '500k', etc. "
                        "(default: 100k)")
    p.add_argument("--agents", type=int, default=1,
                   help="Number of concurrent agents (default: 1)")
    p.add_argument("--requests", type=int, default=None,
                   help="Requests per agent per day (optional, used to compute "
                        "cost-per-request)")
    p.add_argument("--input-ratio", type=float, default=DEFAULT_INPUT_RATIO,
                   help=f"Input-token share (0-1). Default: {DEFAULT_INPUT_RATIO}")
    p.add_argument("--json", action="store_true",
                   help="Emit JSON instead of a pretty table")
    p.add_argument("--list-models", action="store_true",
                   help="List all supported models and exit")
    p.add_argument("-V", "--version", action="version",
                   version=f"%(prog)s {__version__}")
    return p


def _list_models() -> None:
    Console, Table = _try_rich()
    rows = [(m.name, m.provider,
             fmt_usd(m.input_per_mtok), fmt_usd(m.output_per_mtok),
             f"{m.context_window:,}") for m in all_models()]
    if Console is None:
        print(f"\n{'Model':<22}{'Provider':<12}{'Input':>10}"
              f"{'Output':>10}{'Context':>12}")
        print("-" * 66)
        for r in rows:
            print(f"{r[0]:<22}{r[1]:<12}{r[2]:>10}{r[3]:>10}{r[4]:>12}")
        return
    console = Console()
    table = Table(title="[bold]Supported models[/bold]", title_style="bold cyan")
    table.add_column("Model", style="cyan")
    table.add_column("Provider", style="dim")
    table.add_column("Input $/Mtok", justify="right")
    table.add_column("Output $/Mtok", justify="right")
    table.add_column("Context", justify="right")
    for r in rows:
        table.add_row(*r)
    console.print(table)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.list_models:
        _list_models()
        return 0

    if not args.model and not args.compare:
        parser.print_help()
        return 2

    try:
        tokens = parse_tokens(args.tokens)
    except ValueError:
        print(f"error: could not parse --tokens '{args.tokens}'", file=sys.stderr)
        return 2

    if not 0.0 <= args.input_ratio <= 1.0:
        print("error: --input-ratio must be between 0 and 1", file=sys.stderr)
        return 2

    model_names = args.compare if args.compare else [args.model]

    breakdowns: list[CostBreakdown] = []
    for name in model_names:
        try:
            m = resolve(name)
        except KeyError:
            print(f"error: unknown model '{name}'. "
                  "Run `agent-cost --list-models` to see supported models.",
                  file=sys.stderr)
            return 2
        breakdowns.append(compute(
            m,
            tokens_per_agent_per_day=tokens,
            agents=args.agents,
            requests_per_agent_per_day=args.requests,
            input_ratio=args.input_ratio,
        ))

    if args.json:
        payload = [asdict(b) for b in breakdowns]
        print(json.dumps(payload if len(payload) > 1 else payload[0], indent=2))
        return 0

    if args.compare:
        render_compare(breakdowns)
    else:
        render_single(breakdowns[0])
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
