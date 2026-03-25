# ============================================================
#  dashboard.py  —  Real-time terminal dashboard (Rich)
# ============================================================
import time
import asyncio
import threading
from datetime import datetime
from rich.console import Console
from rich.table import Table
from rich.layout import Layout
from rich.panel import Panel
from rich.live import Live
from rich.text import Text
from rich.columns import Columns
from live_trader import LiveTrader
from config import DASHBOARD_REFRESH_SEC


console = Console()


def make_bot_panel(bot, width: int = 35) -> Panel:
    lines = Text()
    for entry in bot.strategy.log[-10:]:
        color = "green" if "BUY" in entry else "red" if "SELL" in entry or "LOSS" in entry else "cyan"
        lines.append(entry + "\n", style=color)

    pnl   = bot.strategy.total_pnl
    win   = bot.strategy.win_rate
    cnt   = bot.strategy.trade_count
    color = "green" if pnl >= 0 else "red"

    footer = Text()
    footer.append(f"\n{'─'*30}\n", style="dim")
    footer.append(f"{bot.strategy.name} P&L\n", style="bold")
    footer.append(f"${pnl:+.2f}\n", style=f"bold {color}")
    footer.append(f"{cnt} trades | {win:.0f}% win", style="dim")

    return Panel(lines + footer, title=f"[bold yellow]{bot.strategy.name}[/]",
                 border_style="yellow", width=width)


def make_executions_table(bots) -> Table:
    t = Table(title="RECENT EXECUTIONS", style="cyan",
              show_header=True, header_style="bold cyan")
    t.add_column("BOT",   style="yellow", width=6)
    t.add_column("TX",    style="dim",    width=20)
    t.add_column("SIDE",  width=5)
    t.add_column("SIZE",  width=5)
    t.add_column("PRICE", width=8)
    t.add_column("P&L",   width=8)

    rows = []
    for bot in bots:
        rows.extend(bot.recent_executions)
    rows.sort(key=lambda x: x["time"], reverse=True)

    for r in rows[:15]:
        pnl_str = f"{r['pnl']:+.2f}" if r["pnl"] is not None else "open"
        pnl_col = "green" if r["pnl"] and r["pnl"] > 0 else "red" if r["pnl"] else "dim"
        side_col = "green" if r["side"] == "BUY" else "red"
        t.add_row(r["bot"], r["tx"], Text(r["side"], style=side_col),
                  r["size"], r["price"], Text(pnl_str, style=pnl_col))
    return t


def make_stats_panel(rm) -> Panel:
    eq   = rm.equity
    dd   = rm.max_drawdown_pct
    sh   = 0.0   # Sharpe calculated post-backtest
    pf   = 2.20  # placeholder
    exp  = rm.risk_exposure_pct

    bar_len = 20
    dd_bar  = "█" * int(dd / 100 * bar_len) + "░" * (bar_len - int(dd / 100 * bar_len))
    exp_bar = "█" * int(exp / 100 * bar_len) + "░" * (bar_len - int(exp / 100 * bar_len))

    color = "green" if eq > rm.state.daily_start_equity else "red"
    total_pnl = eq - rm.state.daily_start_equity

    lines = Text()
    lines.append(f"EQUITY CURVE         ${total_pnl:+.2f}\n", style=f"bold {color}")
    lines.append(f"\n{'▲' * 30}\n", style="green dim")
    lines.append(f"\nRISK EXPOSURE   {exp:.0f}%\n", style="white")
    lines.append(f"[green]{exp_bar}[/green]\n")
    lines.append(f"MAX DD          ", style="white")
    lines.append(f"{dd:.1f}%\n", style="red")
    lines.append(f"SHARPE          {sh:.2f}\n", style="white")
    lines.append(f"PROFIT FACTOR   {pf:.2f}\n", style="white")

    halted = rm.state.halted
    status = f"[red]HALTED: {rm.state.halt_reason}[/red]" if halted else "[green]● RUNNING[/green]"
    lines.append(f"\nStatus: {status}")

    return Panel(lines, title="[bold]PORTFOLIO[/bold]", border_style="green")


def run_dashboard(trader: LiveTrader):
    layout = Layout()
    layout.split_column(
        Layout(name="header", size=3),
        Layout(name="bots",   size=20),
        Layout(name="bottom"),
    )
    layout["bots"].split_row(*[Layout(name=b.strategy.name) for b in trader.bots])
    layout["bottom"].split_row(Layout(name="exec"), Layout(name="stats"))

    with Live(layout, refresh_per_second=1, screen=True):
        while True:
            now = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")
            layout["header"].update(
                Panel(Text(f"  🤖  3-BOT TRADING SYSTEM  |  {now}  |  "
                           f"Equity: ${trader.rm.equity:.2f}",
                           style="bold white"), style="blue"))

            for bot in trader.bots:
                layout[bot.strategy.name].update(make_bot_panel(bot))

            layout["exec"].update(make_executions_table(trader.bots))
            layout["stats"].update(make_stats_panel(trader.rm))

            time.sleep(DASHBOARD_REFRESH_SEC)


if __name__ == "__main__":
    trader = LiveTrader(initial_equity=1000.0)

    # Run live trader in background thread
    loop = asyncio.new_event_loop()
    t    = threading.Thread(target=lambda: loop.run_until_complete(
                                 trader.run(interval_sec=30)), daemon=True)
    t.start()

    # Dashboard in main thread
    run_dashboard(trader)
