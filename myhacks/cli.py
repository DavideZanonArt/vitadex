from __future__ import annotations

import json
import os
import secrets
from pathlib import Path
from typing import Annotated

import typer
import uvicorn
import yaml
from rich import print

from myhacks.constitution import Constitution, ConstitutionMissingError
from myhacks.core.config import get_settings
from myhacks.core.records import connect, init_records, validate_records, write_manifest
from myhacks.costs.budget import UsageLog
from myhacks.costs.estimator import CostEstimator
from myhacks.costs.optimizer import CostOptimizer
from myhacks.costs.policy import budget_for_profile
from myhacks.costs.usage_log import UsageLogService
from myhacks.integrations.codex_harness.adapter import CodexHarnessAdapter
from myhacks.integrations.codex_harness.config import load_codex_config
from myhacks.migrations.sqlite_to_markdown import migrate_sqlite_to_markdown
from myhacks.models.approval import ApprovalRecord
from myhacks.models.followup import FollowupRecord
from myhacks.models.memory import MemoryRecord
from myhacks.models.task import TaskRecord
from myhacks.panels.base import Panel
from myhacks.services.agent_intake_service import AgentIntakeService
from myhacks.services.approval_service import ApprovalService
from myhacks.services.audit_service import AuditService
from myhacks.services.dashboard_service import DashboardService
from myhacks.services.followup_service import FollowupService
from myhacks.services.memory_service import MemoryService
from myhacks.services.panel_service import PanelService
from myhacks.services.planning_service import PlanningService
from myhacks.services.skill_service import SkillService
from myhacks.services.task_service import TaskService
from myhacks.skills.exporter import SkillExporter
from myhacks.skills.validator import validate_exportable_manifests
from myhacks.web.app import create_web_app

app = typer.Typer(help="MyHacks is a local-first personal OS for Codex.")
memory_app = typer.Typer(help="Structured memory.")
task_app = typer.Typer(help="Operational tasks.")
skills_app = typer.Typer(help="Available skills.")
approvals_app = typer.Typer(help="Approval queue.")
followups_app = typer.Typer(help="Follow-up.")
logs_app = typer.Typer(help="Audit logs.")
agent_app = typer.Typer(help="End-to-end agent flows.")
costs_app = typer.Typer(help="Token budgets and cost optimization.")
codex_app = typer.Typer(help="Codex harness integration.")
constitution_app = typer.Typer(help="Project operating constitution.")
panel_app = typer.Typer(help="Panel workspace.")
demo_app = typer.Typer(help="Anonymous demo data.")
records_app = typer.Typer(help="Manage local Markdown records.")
migrate_app = typer.Typer(help="One-way migration helpers for legacy local runtimes.")
app.add_typer(memory_app, name="memory")
app.add_typer(task_app, name="task")
app.add_typer(skills_app, name="skills")
app.add_typer(approvals_app, name="approvals")
app.add_typer(followups_app, name="followups")
app.add_typer(logs_app, name="logs")
app.add_typer(agent_app, name="agent")
app.add_typer(costs_app, name="costs")
app.add_typer(codex_app, name="codex")
app.add_typer(constitution_app, name="constitution")
app.add_typer(panel_app, name="panel")
app.add_typer(demo_app, name="demo")
app.add_typer(records_app, name="records")
app.add_typer(migrate_app, name="migrate")


def _conn():
    settings = get_settings()
    ignore_constitution = os.getenv("MYHACKS_IGNORE_CONSTITUTION") or os.getenv("PRIVATE_OS_IGNORE_CONSTITUTION") or "false"
    if ignore_constitution.lower() not in {"1", "true", "yes"}:
        try:
            Constitution(settings.root, settings.state_root).load()
        except ConstitutionMissingError as exc:
            typer.echo(str(exc), err=True)
            raise typer.Exit(code=2) from exc
    conn = connect(settings.records_dir, events_dir=settings.events_dir)
    init_records(conn)
    return conn


def _services():
    conn = _conn()
    settings = get_settings()
    memory = MemoryService(conn, settings.state_root, memory_dir=settings.memory_dir)
    tasks = TaskService(conn)
    return conn, settings, memory, tasks


@app.command()
def init() -> None:
    """Initialize the Markdown runtime folders and local Markdown records."""
    settings = get_settings()
    conn = connect(settings.records_dir, events_dir=settings.events_dir)
    init_records(conn)
    for folder in [
        settings.data_dir,
        settings.logs_dir,
        settings.memory_dir,
        settings.workspace_dir,
        settings.events_dir,
        settings.config_dir,
        settings.schemas_dir,
        settings.exports_dir,
    ]:
        folder.mkdir(parents=True, exist_ok=True)
    MemoryService(conn, settings.state_root, memory_dir=settings.memory_dir).markdown.ensure_files()
    print("[green]MyHacks initialized[/green]")
    print(f"Local runtime: {settings.state_root}")
    print(f"Markdown memory: {settings.memory_dir}")
    print(f"Markdown records: {settings.records_dir}")
    print("Safe mode enabled: no external sends, no payments, no signatures.")


@app.command()
def dashboard() -> None:
    conn = _conn()
    print(DashboardService(conn).render())


@app.command()
def doctor(json_output: Annotated[bool, typer.Option("--json", help="Print JSON instead of text.")] = False) -> None:
    """Check the local Markdown runtime and report outdated legacy configuration."""
    settings = get_settings()
    conn = connect(settings.records_dir, events_dir=settings.events_dir)
    init_records(conn)
    validation = validate_records(conn)
    legacy_env = [
        name
        for name in ["MYHACKS_DB_PATH", "PRIVATE_OS_DB_PATH"]
        if os.getenv(name)
    ]
    local_env_issues = _legacy_env_file_issues(settings.root)
    legacy_files = _legacy_db_files(settings.state_root, settings.data_dir)
    result = {
        "ok": validation.ok and not legacy_env and not local_env_issues and not legacy_files,
        "root": str(settings.root),
        "state_root": str(settings.state_root),
        "records_dir": str(settings.records_dir),
        "events_dir": str(settings.events_dir),
        "config_dir": str(settings.config_dir),
        "schemas_dir": str(settings.schemas_dir),
        "exports_dir": str(settings.exports_dir),
        "record_validation": validation.model_dump(),
        "legacy_env": legacy_env,
        "legacy_env_files": local_env_issues,
        "legacy_files": legacy_files,
    }
    if json_output:
        print_json(result)
    else:
        print("[green]MyHacks doctor[/green]" if result["ok"] else "[yellow]MyHacks doctor found issues[/yellow]")
        print(f"Root: {settings.root}")
        print(f"State root: {settings.state_root}")
        print(f"Markdown records: {settings.records_dir}")
        print(f"Records: {validation.records}; validation ok: {validation.ok}")
        for issue in validation.issues:
            print(f"- {issue.path}: {issue.message}")
        for name in legacy_env:
            print(f"- Legacy env var is still set: {name}")
        for local_env_issue in local_env_issues:
            print(f"- {local_env_issue}")
        for path in legacy_files:
            print(f"- Legacy DB-like file found: {path}")
    if not result["ok"]:
        raise typer.Exit(code=1)


@app.command("serve")
def serve() -> None:
    conn, settings, _, _ = _services()
    path = PanelService(conn, settings.state_root, workspace_dir=settings.workspace_dir).serve_static()
    print(f"Local dashboard initialized: {path}")
    print("Open it locally. Risk: do not expose this folder on a public network.")


@app.command("web")
def web(
    host: Annotated[str, typer.Option("--host")] = "127.0.0.1",
    port: Annotated[int, typer.Option("--port")] = 8765,
) -> None:
    """Start the local read-only web dashboard."""
    settings = get_settings()
    access_token = secrets.token_urlsafe(24)
    app_instance = create_web_app(
        root=settings.root,
        state_root=settings.state_root,
        records_dir=settings.records_dir,
        access_token=access_token,
    )
    print(f"Local web dashboard: http://{host}:{port}/?access_token={access_token}")
    print("Read-only mode enabled. Do not expose this port on a public network.")
    uvicorn.run(app_instance, host=host, port=port, log_level="warning")


@demo_app.command("seed")
def demo_seed() -> None:
    """Seed an anonymous local demo dataset."""
    conn, _, memory, tasks = _services()
    task = tasks.create(
        TaskRecord(
            title="Compare two anonymous temporary housing options",
            description="Demo task using synthetic data only.",
            area="home",
            goal="Prepare a safe shortlist and draft outreach without sending anything.",
            status="active",
            priority="high",
            autonomy_level="A2",
            constraints=[
                "Use only anonymous demo details.",
                "Do not send messages without approval.",
                "Keep the decision reversible.",
            ],
            assumptions=[
                "Commute should stay under 30 minutes.",
                "Reliable connectivity matters more than decorative amenities.",
            ],
            missing_info=["final viewing date", "exact monthly utility costs"],
            next_actions=[
                "Compare total monthly cost.",
                "Draft one availability request.",
                "Ask for contract terms before deciding.",
            ],
            selected_skill="housing_search",
        )
    )
    memory_record = memory.add(
        MemoryRecord(
            text="Demo operator prefers short commutes, predictable costs, and written confirmations.",
            type="preference",
            area="home",
            sensitivity="public",
            source="system",
            confidence="high",
            tags=["demo", "housing"],
        )
    )
    approval = ApprovalService(conn).create(
        ApprovalRecord(
            task_id=task.id,
            action_type="send_message",
            title="Send anonymous availability request",
            description="Demo approval for a draft message. No real recipient is configured.",
            payload={"template": "templates/emails/housing-request-en.md", "mode": "draft_only"},
            risk_level="low",
            sensitivity_level="public",
        )
    )
    followup = FollowupService(conn).create(
        FollowupRecord(
            task_id=task.id,
            title="Check whether the demo listing contact replied",
            due_date="2099-01-07",
            trigger_condition="No response after seven days.",
            action="Review the draft and decide whether a follow-up is still useful.",
            approval_required=False,
        )
    )
    print_json(
        {
            "seeded": True,
            "story": "Anonymous temporary housing shortlist with memory, task state, approval queue, and follow-up.",
            "task_id": task.id,
            "memory_id": memory_record.id,
            "approval_id": approval.id,
            "followup_id": followup.id,
            "note": "Synthetic demo data only. Safe to inspect with `myhacks dashboard` or `myhacks web`.",
            "next_steps": [
                "Run `myhacks dashboard` to see the connected local state.",
                "Run `myhacks task show <task_id>` to inspect the operational task.",
                "Run `myhacks approvals list` to see the draft-only external action.",
                "Run `myhacks followups list` to see the pending next step.",
                "Run `myhacks web` for the local read-only dashboard.",
            ],
        }
    )


@panel_app.command("list")
def panel_list() -> None:
    conn, settings, _, _ = _services()
    for panel in PanelService(conn, settings.state_root, workspace_dir=settings.workspace_dir).list():
        print(f"{panel.id} | {panel.type} | {panel.status} | {panel.title}")


@panel_app.command("show")
def panel_show(panel_id: str, json_output: Annotated[bool, typer.Option("--json")] = False) -> None:
    conn, settings, _, _ = _services()
    service = PanelService(conn, settings.state_root, workspace_dir=settings.workspace_dir)
    panel = service.get(panel_id)
    if json_output:
        typer.echo(service.render_json(panel_id))
    else:
        typer.echo(service.renderer.markdown(panel))


@panel_app.command("create")
def panel_create(
    type: Annotated[str, typer.Option("--type")],
    title: Annotated[str, typer.Option("--title")],
    content: Annotated[str, typer.Option("--content")] = "",
) -> None:
    conn, settings, _, _ = _services()
    panel = Panel(title=title, type=type, content=content)  # type: ignore[arg-type]
    created = PanelService(conn, settings.state_root, workspace_dir=settings.workspace_dir).create(panel)
    print(f"Panel created: {created.id}")


@panel_app.command("update")
def panel_update(
    panel_id: str,
    content: Annotated[str | None, typer.Option("--content")] = None,
    status: Annotated[str | None, typer.Option("--status")] = None,
) -> None:
    conn, settings, _, _ = _services()
    updated = PanelService(conn, settings.state_root, workspace_dir=settings.workspace_dir).update(
        panel_id, content=content, status=status
    )
    print(f"Panel updated: {updated.id}")


@panel_app.command("from-task")
def panel_from_task(task_id: str) -> None:
    conn, settings, _, _ = _services()
    panel = PanelService(conn, settings.state_root, workspace_dir=settings.workspace_dir).from_task(task_id)
    print(f"Task panel created: {panel.id}")


@panel_app.command("dashboard")
def panel_dashboard() -> None:
    conn, settings, _, _ = _services()
    service = PanelService(conn, settings.state_root, workspace_dir=settings.workspace_dir)
    panel = service.dashboard()
    typer.echo(service.renderer.markdown(panel))


@constitution_app.command("show")
def constitution_show() -> None:
    settings = get_settings()
    typer.echo(Constitution(settings.root, settings.state_root).load())


@constitution_app.command("check")
def constitution_check() -> None:
    settings = get_settings()
    result = Constitution(settings.root, settings.state_root).check()
    print_json(result)
    if not result["ok"]:
        raise typer.Exit(code=1)


@constitution_app.command("update-proposal")
def constitution_update_proposal() -> None:
    settings = get_settings()
    typer.echo(Constitution(settings.root, settings.state_root).update_proposal())


def _codex_adapter() -> CodexHarnessAdapter:
    conn = _conn()
    settings = get_settings()
    return CodexHarnessAdapter(conn, settings.root, load_codex_config(settings.root))


@codex_app.command("status")
def codex_status() -> None:
    status = _codex_adapter().status()
    print(f"Codex harness: mode={status['mode']} enabled={status['enabled']} fail_closed={status['fail_closed']}")


@codex_app.command("bind")
def codex_bind(task_id: str) -> None:
    binding = _codex_adapter().bind_task(task_id)
    print(f"Task bound to Codex thread: {binding.thread.id}")


@codex_app.command("resume")
def codex_resume(task_id: str) -> None:
    result = _codex_adapter().resume_thread(task_id)
    print(f"Codex resume: {result.status}. {result.summary}")


@codex_app.command("run")
def codex_run(task_id: str, dry_run: Annotated[bool, typer.Option("--dry-run")] = True) -> None:
    result = _codex_adapter().run_task(task_id, dry_run=dry_run)
    print(f"Codex run: {result.status}. {result.summary}")


@codex_app.command("threads")
def codex_threads() -> None:
    threads = _codex_adapter().list_threads()
    if not threads:
        print("No Codex thread is currently bound.")
        return
    for thread in threads:
        print(f"{thread.id} | task={thread.task_id} | {thread.title}")


@codex_app.command("export-context")
def codex_export_context(task_id: str) -> None:
    print_json(_codex_adapter().export_context(task_id))


@costs_app.command("estimate")
def costs_estimate(task_id: str) -> None:
    conn, _, _, tasks = _services()
    estimate = CostEstimator().estimate(tasks.get(task_id))
    UsageLogService(conn).record(
        UsageLog(
            task_id=task_id,
            file_reads=estimate.estimated_file_reads,
            subagents=estimate.estimated_subagents,
            tool_calls=estimate.estimated_tool_calls,
            output_lines=estimate.estimated_output_lines,
            estimated=True,
        )
    )
    print_json(estimate.model_dump())


@costs_app.command("budget")
def costs_budget(task_id: str) -> None:
    _, _, _, tasks = _services()
    task = tasks.get(task_id)
    print_json(task.token_budget or {})


@costs_app.command("set-profile")
def costs_set_profile(task_id: str, profile: str) -> None:
    _, _, _, tasks = _services()
    if profile not in {"trivial", "normal", "complex", "expensive"}:
        raise typer.BadParameter("Valid profiles: trivial|normal|complex|expensive")
    task = tasks.get(task_id)
    task.cost_profile = profile  # type: ignore[assignment]
    task.token_budget = budget_for_profile(task.id, task.cost_profile).model_dump()
    tasks.save(task)
    if profile == "expensive":
        print("Expensive profile: requires a plan and explicit approval before execution.")
    print_json({"task_id": task.id, "cost_profile": task.cost_profile, "token_budget": task.token_budget})


@costs_app.command("report")
def costs_report() -> None:
    print_json(UsageLogService(_conn()).report())


@costs_app.command("optimize")
def costs_optimize(task_id: str) -> None:
    _, _, _, tasks = _services()
    task = tasks.get(task_id)
    if not task.token_budget:
        task.token_budget = budget_for_profile(task.id, task.cost_profile or "normal").model_dump()
        tasks.save(task)
    logs = [log for log in UsageLogService(_conn()).list() if log.task_id == task_id]
    decision = CostOptimizer().optimize(budget_for_profile(task.id, task.cost_profile or "normal"), logs)
    print_json(decision.model_dump())


@agent_app.command("intake")
def agent_intake(
    message: str,
    json_output: Annotated[bool, typer.Option("--json", help="Print JSON instead of Markdown.")] = False,
) -> None:
    """Turn a free-form message into a task, plan, dry-run, approvals, and follow-ups."""
    conn, _, memory, tasks = _services()
    result = AgentIntakeService(conn, memory, tasks).intake(message)
    if json_output:
        print_json(result)
    else:
        typer.echo(result["markdown"])


@memory_app.command("add")
def memory_add(
    text: Annotated[str, typer.Option("--text")],
    type: Annotated[str, typer.Option("--type")],
    area: Annotated[str, typer.Option("--area")],
    confidence: Annotated[str, typer.Option("--confidence")] = "medium",
    source: Annotated[str, typer.Option("--source")] = "user_explicit",
    sensitivity: Annotated[str, typer.Option("--sensitivity")] = "personal",
    scope: Annotated[str, typer.Option("--scope")] = "private_life",
    tags: Annotated[str, typer.Option("--tags")] = "",
) -> None:
    _, _, memory, _ = _services()
    record = MemoryRecord(
        text=text,
        type=type,
        area=area,  # type: ignore[arg-type]
        confidence=confidence,  # type: ignore[arg-type]
        source=source,  # type: ignore[arg-type]
        sensitivity=sensitivity,  # type: ignore[arg-type]
        scope=scope,  # type: ignore[arg-type]
        tags=[t.strip() for t in tags.split(",") if t.strip()],
    )
    memory.add(record)
    print(f"Memory added: {record.id}")


@memory_app.command("list")
def memory_list(all: Annotated[bool, typer.Option("--all")] = False) -> None:
    _, _, memory, _ = _services()
    for record in memory.list(active_only=not all):
        print(f"{record.id} | {record.area} | {record.type} | {record.text}")


@memory_app.command("search")
def memory_search(query: str) -> None:
    _, _, memory, _ = _services()
    for record in memory.search(query):
        print(f"{record.id} | {record.area} | {record.text}")


@memory_app.command("export")
def memory_export() -> None:
    _, _, memory, _ = _services()
    print(f"Export created: {memory.export_markdown()}")


@memory_app.command("review")
def memory_review() -> None:
    _, _, memory, _ = _services()
    for record in memory.review():
        print(f"{record.id} | {record.review_status} | {record.confidence} | {record.text}")


@memory_app.command("compact")
def memory_compact() -> None:
    _, _, memory, _ = _services()
    print(f"Compaction updated: {memory.compact()}")


@memory_app.command("reflect")
def memory_reflect() -> None:
    _, _, memory, _ = _services()
    print(f"Reflection generated: {memory.reflect()}")


@memory_app.command("export-markdown")
def memory_export_markdown() -> None:
    _, _, memory, _ = _services()
    print(f"Markdown export created: {memory.export_markdown()}")


@memory_app.command("import-markdown")
def memory_import_markdown(path: Path) -> None:
    _, _, memory, _ = _services()
    records = memory.import_markdown(path)
    print(f"Imported memories: {len(records)}")


@memory_app.command("diff")
def memory_diff() -> None:
    _, _, memory, _ = _services()
    print_json(memory.diff())


@memory_app.command("stale")
def memory_stale() -> None:
    _, _, memory, _ = _services()
    for record in memory.stale():
        print(f"{record.id} | expires={record.expires_at} | {record.text}")


@memory_app.command("promote-from-task")
def memory_promote_from_task(task_id: str) -> None:
    _, _, memory, _ = _services()
    record = memory.promote_from_task(task_id)
    print(f"Memory promoted from task for review: {record.id}")


@memory_app.command("deactivate")
def memory_deactivate(memory_id: str) -> None:
    _, _, memory, _ = _services()
    memory.deactivate(memory_id)
    print(f"Memory deactivated: {memory_id}")


@records_app.command("rebuild-memory")
def records_rebuild_memory() -> None:
    """Rebuild local memory record files from Markdown memory files."""
    _, _, memory, _ = _services()
    records = memory.rebuild_records_from_markdown()
    print(f"Memory records rebuilt from Markdown: {len(records)} records")


@records_app.command("validate")
def records_validate(json_output: Annotated[bool, typer.Option("--json", help="Print JSON instead of text.")] = False) -> None:
    """Validate local Markdown record files."""
    settings = get_settings()
    conn = connect(settings.records_dir, events_dir=settings.events_dir)
    init_records(conn)
    result = validate_records(conn)
    if json_output:
        print_json(result.model_dump())
    else:
        print(f"Records: {result.records}")
        print("Validation: ok" if result.ok else "Validation: failed")
        for issue in result.issues:
            print(f"- {issue.path}: {issue.message}")
    if not result.ok:
        raise typer.Exit(code=1)


@records_app.command("manifest")
def records_manifest() -> None:
    """Write derived record indexes from the Markdown record files."""
    settings = get_settings()
    conn = connect(settings.records_dir, events_dir=settings.events_dir)
    init_records(conn)
    manifest = write_manifest(conn)
    print_json(
        {
            "records": manifest["total"],
            "manifest": str(settings.records_dir / "MANIFEST.md"),
            "index": str(settings.records_dir / "index.json"),
        }
    )


@migrate_app.command("sqlite-to-markdown")
def migrate_sqlite_to_markdown_command(
    source: Annotated[Path, typer.Option("--source", exists=True, file_okay=True, dir_okay=False, readable=True)],
    target: Annotated[Path, typer.Option("--target", file_okay=False, dir_okay=True, writable=True)],
) -> None:
    """Import a legacy SQLite runtime into Markdown records."""
    print_json(migrate_sqlite_to_markdown(source, target))


@task_app.command("create")
def task_create(
    title: Annotated[str, typer.Option("--title")],
    area: Annotated[str, typer.Option("--area")],
    goal: Annotated[str, typer.Option("--goal")],
    description: Annotated[str, typer.Option("--description")] = "",
    priority: Annotated[str, typer.Option("--priority")] = "medium",
    autonomy_level: Annotated[str, typer.Option("--autonomy-level")] = "A2",
) -> None:
    _, _, _, tasks = _services()
    task = TaskRecord(
        title=title,
        area=area,
        goal=goal,
        description=description,
        priority=priority,  # type: ignore[arg-type]
        autonomy_level=autonomy_level,  # type: ignore[arg-type]
    )
    tasks.create(task)
    print(f"Task created: {task.id}")


@task_app.command("list")
def task_list() -> None:
    _, _, _, tasks = _services()
    for task in tasks.list():
        print(f"{task.id} | {task.status} | {task.priority} | {task.title}")


@task_app.command("show")
def task_show(task_id: str) -> None:
    _, _, _, tasks = _services()
    print_json(tasks.get(task_id).model_dump())


@task_app.command("plan")
def task_plan(task_id: str) -> None:
    conn, _, memory, tasks = _services()
    plan = PlanningService(conn, memory, tasks).create_plan(task_id)
    print_json(plan.model_dump())


@task_app.command("execute")
def task_execute(task_id: str, dry_run: Annotated[bool, typer.Option("--dry-run")] = True) -> None:
    conn, _, memory, tasks = _services()
    result = PlanningService(conn, memory, tasks).execute(task_id, dry_run=dry_run)
    print_json(result)


@task_app.command("update-status")
def task_update_status(task_id: str, status: str) -> None:
    _, _, _, tasks = _services()
    tasks.update_status(task_id, status)
    print(f"Status updated: {task_id} -> {status}")


@task_app.command("add-note")
def task_add_note(task_id: str, note: str) -> None:
    _, _, _, tasks = _services()
    tasks.add_note(task_id, note)
    print("Note added.")


@task_app.command("close")
def task_close(task_id: str) -> None:
    _, _, _, tasks = _services()
    tasks.update_status(task_id, "done")
    print(f"Task closed: {task_id}")


@task_app.command("archive")
def task_archive(task_id: str) -> None:
    _, _, _, tasks = _services()
    tasks.update_status(task_id, "archived")
    print(f"Task archived: {task_id}")


@skills_app.command("list")
def skills_list() -> None:
    for skill in SkillService().list():
        print(f"{skill.id} | {skill.name} | max {skill.max_autonomy_level}")


@skills_app.command("show")
def skills_show(skill_id: str) -> None:
    print_json(SkillService().get(skill_id).manifest.model_dump())


@skills_app.command("match")
def skills_match(task_id: str) -> None:
    _, _, _, tasks = _services()
    skill = SkillService().match(tasks.get(task_id))
    print(f"Recommended skill: {skill.manifest.id} - {skill.manifest.name}")


@skills_app.command("export")
def skills_export(
    target: Annotated[Path, typer.Option("--target")],
    skill: Annotated[str | None, typer.Option("--skill")] = None,
) -> None:
    exported = SkillExporter(target).export(skill)
    for path in exported:
        print(f"Skill exported: {path}")


@skills_app.command("validate")
def skills_validate() -> None:
    result = validate_exportable_manifests()
    print_json(result)
    if any(errors for errors in result.values()):
        raise typer.Exit(code=1)


@skills_app.command("build")
def skills_build() -> None:
    result = validate_exportable_manifests()
    if any(errors for errors in result.values()):
        print_json(result)
        raise typer.Exit(code=1)
    print("Skill build OK: exportable manifests are valid.")


@approvals_app.command("list")
def approvals_list(status: Annotated[str | None, typer.Option("--status")] = None) -> None:
    service = ApprovalService(_conn())
    for approval in service.list(status):
        print(f"{approval.id} | {approval.status} | {approval.action_type} | {approval.title}")


@approvals_app.command("show")
def approvals_show(approval_id: str) -> None:
    print_json(ApprovalService(_conn()).get(approval_id).model_dump())


@approvals_app.command("approve")
def approvals_approve(
    approval_id: str, notes: Annotated[str | None, typer.Option("--notes")] = None
) -> None:
    ApprovalService(_conn()).approve(approval_id, notes)
    print(f"Approval granted: {approval_id}")


@approvals_app.command("reject")
def approvals_reject(
    approval_id: str, notes: Annotated[str | None, typer.Option("--notes")] = None
) -> None:
    ApprovalService(_conn()).reject(approval_id, notes)
    print(f"Approval rejected: {approval_id}")


@followups_app.command("list")
def followups_list(status: Annotated[str | None, typer.Option("--status")] = None) -> None:
    for followup in FollowupService(_conn()).list(status):
        print(f"{followup.id} | {followup.status} | {followup.due_date} | {followup.title}")


@followups_app.command("due")
def followups_due() -> None:
    for followup in FollowupService(_conn()).due():
        print(f"{followup.id} | {followup.due_date} | {followup.title}")


@followups_app.command("complete")
def followups_complete(followup_id: str) -> None:
    FollowupService(_conn()).complete(followup_id)
    print(f"Follow-up completed: {followup_id}")


@followups_app.command("cancel")
def followups_cancel(followup_id: str) -> None:
    FollowupService(_conn()).cancel(followup_id)
    print(f"Follow-up canceled: {followup_id}")


@logs_app.command("list")
def logs_list() -> None:
    for log in AuditService(_conn()).list():
        print(f"{log['id']} | {log['timestamp']} | {log['event_type']} | {log['summary']}")


@logs_app.command("show")
def logs_show(log_id: str) -> None:
    print_json(AuditService(_conn()).show(log_id) or {})


def _legacy_env_file_issues(root: Path) -> list[str]:
    issues: list[str] = []
    for env_file in [root / ".env.local", root / ".env"]:
        if not env_file.exists():
            continue
        text = env_file.read_text(encoding="utf-8")
        for name in ["MYHACKS_DB_PATH", "PRIVATE_OS_DB_PATH"]:
            if name in text:
                issues.append(f"{env_file} contains legacy {name}")
    return issues


def _legacy_db_files(state_root: Path, data_dir: Path) -> list[str]:
    candidates: list[Path] = []
    if state_root.exists():
        candidates.extend(path for path in state_root.iterdir() if path.is_file())
    if data_dir.exists():
        candidates.extend(path for path in data_dir.rglob("*") if path.is_file())
    return sorted({str(path) for path in candidates if path.suffix.lower() in {".sqlite", ".sqlite3", ".db"}})


def print_json(data: object) -> None:
    typer.echo(json.dumps(data, ensure_ascii=False, indent=2))


def load_yaml_task(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    app()
