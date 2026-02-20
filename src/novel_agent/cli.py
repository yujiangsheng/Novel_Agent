from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from novel_agent.config import load_config
from novel_agent.models import NovelState, SynopsisInput
from novel_agent.pipeline import NovelPipeline
from novel_agent.state import StateStore
from novel_agent.utils.io import load_json
from novel_agent.utils.logging import setup_logger

app = typer.Typer(help="Local LLM Agentic Novel Writer")
console = Console()


@app.command()
def run(
    config: Path = typer.Option(..., exists=True, help="配置文件路径"),
    input: Path = typer.Option(..., exists=True, help="梗概输入 JSON"),
    output: Path = typer.Option(Path("runs/default"), help="输出目录"),
) -> None:
    """Run full novel generation pipeline from structured synopsis input."""

    cfg = load_config(config)
    persist_logs = (not cfg.privacy.enabled) or cfg.privacy.persist_logs
    logger = setup_logger(
        output / "logs" / "pipeline.log",
        enable_file_logging=persist_logs,
    )

    synopsis_data = load_json(input)
    synopsis = SynopsisInput.model_validate(synopsis_data)

    pipeline = NovelPipeline(cfg, output, logger)
    state = pipeline.run(synopsis)
    console.print(f"[green]完成[/green]：已生成 {len(state.chapter_drafts)} 章，输出目录：{output}")


@app.command()
def report(
    output: Path = typer.Option(Path("runs/default"), help="运行输出目录"),
) -> None:
    """Show aggregated chapter-level metrics and final audit summary."""

    store = StateStore(output)
    if not store.exists():
        console.print("[red]未找到 state/novel_state.json[/red]")
        raise typer.Exit(code=1)

    state = store.load()
    _print_state_report(state)
    _print_final_audit(output)



def _print_state_report(state: NovelState) -> None:
    """Render chapter QA aggregates and foreshadow completion stats."""

    table = Table(title=f"小说状态总览：{state.writing_spec.title}")
    table.add_column("指标")
    table.add_column("数值")

    qa_count = max(len(state.qa_reports), 1)
    avg_consistency = sum(item.consistency_score for item in state.qa_reports) / qa_count
    avg_arc = sum(item.character_arc_score for item in state.qa_reports) / qa_count
    avg_pacing = sum(item.pacing_score for item in state.qa_reports) / qa_count
    avg_reader = sum(item.reader_total_score for item in state.qa_reports) / qa_count

    open_foreshadow = len([f for f in state.foreshadow_ledger if f.status == "open"])
    paid_foreshadow = len([f for f in state.foreshadow_ledger if f.status == "paid"])

    table.add_row("已生成章节", str(len(state.chapter_drafts)))
    table.add_row("一致性均分", f"{avg_consistency:.2f}")
    table.add_row("人物弧线均分", f"{avg_arc:.2f}")
    table.add_row("节奏均分", f"{avg_pacing:.2f}")
    table.add_row("读者均分", f"{avg_reader:.2f}")
    table.add_row("未回收伏笔", str(open_foreshadow))
    table.add_row("已回收伏笔", str(paid_foreshadow))

    console.print(table)


def _print_final_audit(output: Path) -> None:
    """Render final-audit metrics if report file exists."""

    audit_path = output / "reports" / "final_audit.json"
    if not audit_path.exists():
        return

    audit = load_json(audit_path)

    def normalize_score(value: object) -> float:
        if not isinstance(value, (int, float)):
            return 0.0
        score = float(value)
        if score > 10.0:
            score = score / 10.0
        return max(0.0, min(10.0, score))

    table = Table(title="全书终局审计")
    table.add_column("指标")
    table.add_column("数值")

    table.add_row("一致性", f"{normalize_score(audit.get('consistency_score')):.2f}")
    table.add_row("人物弧线", f"{normalize_score(audit.get('character_arc_score')):.2f}")
    table.add_row("节奏", f"{normalize_score(audit.get('pacing_score')):.2f}")
    table.add_row("伏笔回收率", f"{normalize_score(audit.get('foreshadow_recovery_rate')):.2f}")
    table.add_row(
        "关键问题数",
        str(len(audit.get("critical_issues", []))),
    )
    table.add_row(
        "章级修复建议",
        str(len(audit.get("chapter_level_repairs", []))),
    )

    console.print(table)


if __name__ == "__main__":
    app()
