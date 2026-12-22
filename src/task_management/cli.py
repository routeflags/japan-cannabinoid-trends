"""Command-line wrapper for the local task-management facade.

Thin wrapper only: no transition or gate rules are reimplemented here.  The
only Python import of Cerberus remains ``validation.core``; this CLI calls
``task_management.facade.TaskManager``.

Entry point (plan §3.3 / §7.1):

  python -m task_management.cli <command> ... [--db <path>]

The default database is the ignored local path
``.agents/task-manager/task-manager.db``.  Markdown task/issue documents stay
the canonical content and are referenced by path only.
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys

from task_management.errors import TaskManagerError
from task_management.facade import DEFAULT_DB_PATH, TaskManager

EXIT_OK = 0
EXIT_AUDIT_FINDINGS = 1
EXIT_USAGE_OR_INPUT = 2


def _err(message: str) -> None:
    print(message, file=sys.stderr)


def _emit_json(document: dict) -> None:
    print(json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True))


def _manager(args) -> TaskManager:
    return TaskManager(args.db)


def _add_db(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--db",
        default=argparse.SUPPRESS,
        help=f"local SQLite index path (default: {DEFAULT_DB_PATH})",
    )


def _add_format(parser: argparse.ArgumentParser, *, default: str = "text") -> None:
    parser.add_argument(
        "--format", choices=("text", "json"), default=default,
        help="report output format",
    )
    parser.add_argument("--output", help="write JSON report to this path")


def _emit_report(document: dict, args, human_lines: list[str]) -> None:
    if args.format == "json":
        text = json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True)
        if args.output:
            with open(args.output, "w", encoding="utf-8") as handle:
                handle.write(text + "\n")
            _err(f"report written: {args.output}")
        else:
            print(text)
    else:
        for line in human_lines:
            print(line)
        if args.output:
            _err("--output is only used with --format json")


def cmd_init(args) -> int:
    manager = TaskManager(args.db, auto_init=False)
    applied = manager.initialize()
    print(f"initialized {manager.db_path} (applied migrations: {applied})")
    return EXIT_OK


def cmd_create(args) -> int:
    manager = _manager(args)
    task_id = manager.create(
        args.task_doc,
        args.contract_ref,
        args.created_by,
        study_ref=args.study_ref,
        work_type=args.work_type,
        task_doc_sha256=args.task_doc_sha256,
    )
    print(task_id)
    return EXIT_OK


def cmd_plan(args) -> int:
    manager = _manager(args)
    source_doc = args.source_doc or args.plan_ref
    specs = []
    for item in args.required_ref or []:
        if ":" not in item:
            raise TaskManagerError(
                "--required-ref must be KIND:REF (for example acceptance:C:...)"
            )
        kind, ref = item.split(":", 1)
        specs.append(
            {
                "kind": kind,
                "ref": ref,
                "source_doc_path": source_doc,
                "source_doc_sha256": args.source_doc_sha256,
            }
        )
    actor = args.actor or "cli"
    manager.plan(args.task_id, actor, args.plan_ref, specs)
    return EXIT_OK


def cmd_record_required_ref(args) -> int:
    manager = _manager(args)
    required_ref_id = manager.record_required_ref(
        args.task_id,
        args.actor or "cli",
        args.kind,
        args.ref,
        args.source_doc,
        args.source_doc_sha256,
    )
    print(required_ref_id)
    return EXIT_OK


def cmd_record_waiver(args) -> int:
    manager = _manager(args)
    manager.record_waiver(
        args.task_id,
        args.actor or args.owner,
        args.required_ref_id,
        args.owner,
        args.reason_ref,
        args.waived_at,
    )
    return EXIT_OK


def cmd_claim(args) -> int:
    manager = _manager(args)
    claim_id = manager.claim(args.task_id, args.agent, args.ttl_minutes)
    print(claim_id)
    return EXIT_OK


def cmd_release_claim(args) -> int:
    manager = _manager(args)
    manager.release_claim(args.task_id, args.agent)
    return EXIT_OK


def cmd_start(args) -> int:
    manager = _manager(args)
    manager.start(args.task_id, args.agent)
    return EXIT_OK


def cmd_record_artifact(args) -> int:
    manager = _manager(args)
    artifact_id = manager.record_artifact(
        args.task_id,
        args.actor,
        args.ref,
        args.role,
        args.data_layer,
        args.sensitivity,
    )
    print(artifact_id)
    return EXIT_OK


def cmd_record_evaluation(args) -> int:
    manager = _manager(args)
    evaluation_id = manager.record_evaluation(
        args.task_id,
        args.actor or args.evaluator,
        args.artifact,
        args.condition,
        args.result,
        args.evaluator,
        args.evidence,
        args.validation_item,
    )
    print(evaluation_id)
    return EXIT_OK


def cmd_resolve_storage_target(args) -> int:
    manager = _manager(args)
    target_id = manager.resolve_storage_target(
        args.task_id,
        args.actor,
        args.condition,
        args.kind,
        args.target_ref,
        args.result,
        args.evidence,
    )
    print(target_id)
    return EXIT_OK


def cmd_prepare_shipping(args) -> int:
    manager = _manager(args)
    manager.prepare_shipping(args.task_id, args.actor, args.artifact, args.target)
    return EXIT_OK


def cmd_record_inventory(args) -> int:
    manager = _manager(args)
    inventory_id = manager.record_inventory(
        args.task_id,
        args.actor or args.recorded_by,
        args.artifact,
        args.target,
        args.location,
        args.format,
        args.tracking_state,
        args.recorded_by,
        args.sha256,
        args.size,
    )
    print(inventory_id)
    return EXIT_OK


def cmd_mark_shipped(args) -> int:
    manager = _manager(args)
    manager.mark_shipped(
        args.task_id, args.actor, args.artifact, args.target, args.inventory
    )
    return EXIT_OK


def cmd_record_validation(args) -> int:
    manager = _manager(args)
    validation_id = manager.record_validation(
        args.task_id,
        args.actor or args.validated_by,
        args.artifact,
        args.inventory,
        args.item,
        args.result,
        args.mode,
        args.validated_by,
        args.evidence,
        args.storage_condition,
    )
    print(validation_id)
    return EXIT_OK


def cmd_mark_deliverable(args) -> int:
    manager = _manager(args)
    deliverable_id = manager.mark_deliverable(
        args.task_id,
        args.actor,
        args.artifact,
        args.validation_id,
        args.version_ref,
        args.release_candidate_ref,
    )
    print(deliverable_id)
    return EXIT_OK


def cmd_close(args) -> int:
    manager = _manager(args)
    outcome = (
        "non_deliverable"
        if args.outcome == "non-deliverable"
        else args.outcome
    )
    manager.close(
        args.task_id,
        args.actor,
        args.summary_ref,
        outcome,
        args.non_deliverable_reason_ref,
    )
    return EXIT_OK


def cmd_fail(args) -> int:
    manager = _manager(args)
    manager.fail(args.task_id, args.actor, args.reason_ref)
    return EXIT_OK


def cmd_quarantine(args) -> int:
    manager = _manager(args)
    manager.quarantine(
        args.task_id, args.actor, args.reason_ref, args.quarantine_ref
    )
    return EXIT_OK


def cmd_replan(args) -> int:
    manager = _manager(args)
    new_task_id = manager.replan(
        args.task_id,
        args.actor or args.created_by,
        args.new_task_doc,
        args.reason_ref,
        args.created_by,
    )
    print(new_task_id)
    return EXIT_OK


def cmd_update_status(args) -> int:
    manager = _manager(args)
    manager.update_status(args.task_id, args.actor, args.to_status, args.reason_ref)
    return EXIT_OK


def _human_audit(report: dict) -> list[str]:
    lines = [f"audit scope: {report['scope_note']}"]
    for finding in report["findings"]:
        task = finding.get("task_id", "-")
        detail = finding.get("detail") or finding.get("field") or ""
        lines.append(f"FINDING {finding['code']} {task} {detail}".rstrip())
    for warning in report["warnings"]:
        task = warning.get("task_id", "-")
        lines.append(f"WARN    {warning['code']} {task} {warning.get('detail','')}".rstrip())
    summary = report["summary"]
    lines.append(
        f"summary: findings={summary['finding_count']} "
        f"warnings={summary['warning_count']} clean={summary['clean']}"
    )
    return lines


def cmd_audit(args) -> int:
    manager = _manager(args)
    report = manager.audit()
    _emit_report(report, args, _human_audit(report))
    return EXIT_OK if report["summary"]["clean"] else EXIT_AUDIT_FINDINGS


def _human_status(report: dict) -> list[str]:
    lines = [f"scope: {report['scope_note']}"]
    lines.append(f"local tasks: {report['summary']['task_count']}")
    for task in report["tasks"]:
        claim = task["active_claim"]
        claim_text = (
            f" claim={claim['agent_id']}@{claim['expires_at']}" if claim else ""
        )
        lines.append(
            f"{task['task_id']}\t{task['current_status']}\t"
            f"{task['work_type']}\t{task['task_doc_path']}{claim_text}"
        )
    return lines


def cmd_status(args) -> int:
    manager = _manager(args)
    report = manager.status(args.status)
    _emit_report(report, args, _human_status(report))
    return EXIT_OK


def _human_show(report: dict) -> list[str]:
    task = report["task"]
    lines = [f"scope: {report['scope_note']}"]
    lines.append(
        f"task {task['task_id']} status={task['current_status']} "
        f"work_type={task['work_type']}"
    )
    lines.append(
        f"task_doc={task['task_doc_path']} contract={task['contract_ref']} "
        f"study={task['study_ref']}"
    )
    for section in (
        "required_refs", "artifacts", "evaluations", "storage_targets",
        "inventory_records", "validations", "deliverables", "claims",
        "links", "events", "document_refs",
    ):
        lines.append(f"{section}: {len(report[section])}")
    return lines


def cmd_show(args) -> int:
    manager = _manager(args)
    report = manager.show(args.task_id)
    _emit_report(report, args, _human_show(report))
    return EXIT_OK


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m task_management.cli",
        description="Local SQLite task-status index (not a publication/data tool)",
    )
    parser.add_argument(
        "--db", default=DEFAULT_DB_PATH,
        help=f"local SQLite index path (default: {DEFAULT_DB_PATH})",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    init = sub.add_parser("init", help="create/migrate the local index")
    _add_db(init)
    init.set_defaults(handler=cmd_init)

    create = sub.add_parser("create", help="create an open task record")
    create.add_argument("--task-doc", required=True)
    create.add_argument("--contract-ref", required=True)
    create.add_argument("--study-ref")
    create.add_argument("--created-by", required=True)
    create.add_argument("--work-type", default="production")
    create.add_argument("--task-doc-sha256")
    _add_db(create)
    create.set_defaults(handler=cmd_create)

    plan = sub.add_parser("plan", help="record the plan and required refs")
    plan.add_argument("task_id")
    plan.add_argument("--plan-ref", required=True)
    plan.add_argument("--required-ref", action="append", default=[])
    plan.add_argument("--source-doc")
    plan.add_argument("--source-doc-sha256")
    plan.add_argument("--actor")
    _add_db(plan)
    plan.set_defaults(handler=cmd_plan)

    record_ref = sub.add_parser(
        "record-required-ref", help="add a required condition ref after plan"
    )
    record_ref.add_argument("task_id")
    record_ref.add_argument("--kind", required=True)
    record_ref.add_argument("--ref", required=True)
    record_ref.add_argument("--source-doc", required=True)
    record_ref.add_argument(
        "--source-sha256", "--source-doc-sha256", dest="source_doc_sha256"
    )
    record_ref.add_argument("--actor")
    _add_db(record_ref)
    record_ref.set_defaults(handler=cmd_record_required_ref)

    waiver = sub.add_parser("record-waiver", help="record an owner waiver")
    waiver.add_argument("task_id")
    waiver.add_argument("--required-ref-id", type=int, required=True)
    waiver.add_argument("--owner", required=True)
    waiver.add_argument("--reason-ref", required=True)
    waiver.add_argument("--waived-at")
    waiver.add_argument("--actor")
    _add_db(waiver)
    waiver.set_defaults(handler=cmd_record_waiver)

    claim = sub.add_parser("claim", help="acquire a TTL claim")
    claim.add_argument("task_id")
    claim.add_argument("--agent", required=True)
    claim.add_argument("--ttl-minutes", type=float, required=True)
    _add_db(claim)
    claim.set_defaults(handler=cmd_claim)

    release = sub.add_parser("release-claim", help="release the active claim")
    release.add_argument("task_id")
    release.add_argument("--agent", required=True)
    _add_db(release)
    release.set_defaults(handler=cmd_release_claim)

    start = sub.add_parser("start", help="start work as the claim holder")
    start.add_argument("task_id")
    start.add_argument("--agent", required=True)
    _add_db(start)
    start.set_defaults(handler=cmd_start)

    artifact = sub.add_parser("record-artifact", help="record an artifact reference")
    artifact.add_argument("task_id")
    artifact.add_argument("--ref", required=True)
    artifact.add_argument("--role", required=True)
    artifact.add_argument("--data-layer", required=True)
    artifact.add_argument("--sensitivity", required=True)
    artifact.add_argument("--actor", required=True)
    _add_db(artifact)
    artifact.set_defaults(handler=cmd_record_artifact)

    evaluation = sub.add_parser(
        "record-evaluation", help="record an acceptance evaluation"
    )
    evaluation.add_argument("task_id")
    evaluation.add_argument("--artifact", required=True)
    evaluation.add_argument("--condition", required=True)
    evaluation.add_argument("--result", required=True)
    evaluation.add_argument("--evaluator", required=True)
    evaluation.add_argument("--evidence", required=True)
    evaluation.add_argument("--validation-item")
    evaluation.add_argument("--actor")
    _add_db(evaluation)
    evaluation.set_defaults(handler=cmd_record_evaluation)

    target = sub.add_parser(
        "resolve-storage-target", help="record storage target resolution"
    )
    target.add_argument("task_id")
    target.add_argument("--condition", required=True)
    target.add_argument("--kind", required=True)
    target.add_argument("--target-ref", required=True)
    target.add_argument("--result", required=True)
    target.add_argument("--evidence", required=True)
    target.add_argument("--actor", required=True)
    _add_db(target)
    target.set_defaults(handler=cmd_resolve_storage_target)

    prepare = sub.add_parser("prepare-shipping", help="move accepted to shipping_ready")
    prepare.add_argument("task_id")
    prepare.add_argument("--artifact", required=True)
    prepare.add_argument("--target", required=True)
    prepare.add_argument("--actor", required=True)
    _add_db(prepare)
    prepare.set_defaults(handler=cmd_prepare_shipping)

    inventory = sub.add_parser(
        "record-inventory", help="record non-destructive inventory facts"
    )
    inventory.add_argument("task_id")
    inventory.add_argument("--artifact", required=True)
    inventory.add_argument("--target", required=True)
    inventory.add_argument("--location", required=True)
    inventory.add_argument("--sha256")
    inventory.add_argument("--size", type=int)
    inventory.add_argument("--format", required=True)
    inventory.add_argument("--tracking-state", required=True)
    inventory.add_argument("--recorded-by", required=True)
    inventory.add_argument("--actor")
    _add_db(inventory)
    inventory.set_defaults(handler=cmd_record_inventory)

    shipped = sub.add_parser("mark-shipped", help="record shipment (not release)")
    shipped.add_argument("task_id")
    shipped.add_argument("--artifact", required=True)
    shipped.add_argument("--target", required=True)
    shipped.add_argument("--inventory", required=True)
    shipped.add_argument("--actor", required=True)
    _add_db(shipped)
    shipped.set_defaults(handler=cmd_mark_shipped)

    validation = sub.add_parser(
        "record-validation", help="record a validation result"
    )
    validation.add_argument("task_id")
    validation.add_argument("--artifact", required=True)
    validation.add_argument("--item", required=True)
    validation.add_argument("--result", required=True)
    validation.add_argument("--inventory", required=True)
    validation.add_argument("--mode", required=True)
    validation.add_argument("--validated-by", required=True)
    validation.add_argument("--evidence", required=True)
    validation.add_argument("--storage-condition")
    validation.add_argument("--actor")
    _add_db(validation)
    validation.set_defaults(handler=cmd_record_validation)

    deliverable = sub.add_parser(
        "mark-deliverable", help="mark a validated artifact as deliverable candidate"
    )
    deliverable.add_argument("task_id")
    deliverable.add_argument("--artifact", required=True)
    deliverable.add_argument("--validation-id", type=int, required=True)
    deliverable.add_argument("--version-ref", required=True)
    deliverable.add_argument("--release-candidate-ref")
    deliverable.add_argument("--actor", required=True)
    _add_db(deliverable)
    deliverable.set_defaults(handler=cmd_mark_deliverable)

    close = sub.add_parser("close", help="close a task (deliverable or non-deliverable)")
    close.add_argument("task_id")
    close.add_argument("--summary-ref", required=True)
    close.add_argument(
        "--outcome",
        choices=("deliverable", "non-deliverable", "non_deliverable"),
        required=True,
    )
    close.add_argument("--non-deliverable-reason-ref")
    close.add_argument("--actor", required=True)
    _add_db(close)
    close.set_defaults(handler=cmd_close)

    fail = sub.add_parser("fail", help="fail a non-terminal task")
    fail.add_argument("task_id")
    fail.add_argument("--reason-ref", required=True)
    fail.add_argument("--actor", required=True)
    _add_db(fail)
    fail.set_defaults(handler=cmd_fail)

    quarantine = sub.add_parser("quarantine", help="quarantine a non-terminal task")
    quarantine.add_argument("task_id")
    quarantine.add_argument("--reason-ref", required=True)
    quarantine.add_argument("--quarantine-ref")
    quarantine.add_argument("--actor", required=True)
    _add_db(quarantine)
    quarantine.set_defaults(handler=cmd_quarantine)

    replan = sub.add_parser("replan", help="create a successor task after fail/quarantine")
    replan.add_argument("task_id")
    replan.add_argument("--new-task-doc", required=True)
    replan.add_argument("--reason-ref", required=True)
    replan.add_argument("--created-by", required=True)
    replan.add_argument("--actor")
    _add_db(replan)
    replan.set_defaults(handler=cmd_replan)

    update = sub.add_parser(
        "update-status", help="generic allowed transition (operation-owned targets rejected)"
    )
    update.add_argument("task_id")
    update.add_argument("--to-status", required=True)
    update.add_argument("--reason-ref", required=True)
    update.add_argument("--actor", required=True)
    _add_db(update)
    update.set_defaults(handler=cmd_update_status)

    audit = sub.add_parser("audit", help="read-only index integrity audit")
    _add_format(audit)
    _add_db(audit)
    audit.set_defaults(handler=cmd_audit)

    status = sub.add_parser("status", help="read-only local task status report")
    status.add_argument("--status", help="filter by one status")
    _add_format(status)
    _add_db(status)
    status.set_defaults(handler=cmd_status)

    show = sub.add_parser("show", help="read-only detail for one local task")
    show.add_argument("task_id")
    _add_format(show)
    _add_db(show)
    show.set_defaults(handler=cmd_show)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.handler(args))
    except TaskManagerError as error:
        _err(f"task-manager error: {error}")
        return EXIT_USAGE_OR_INPUT
    except (ValueError, OSError, sqlite3.Error) as error:
        _err(f"task-manager error: {error.__class__.__name__}: {error}")
        return EXIT_USAGE_OR_INPUT


if __name__ == "__main__":
    raise SystemExit(main())
