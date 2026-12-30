"""Paired, read-only pi instruction evaluations via Rex. See docs/instruction-checks.md."""

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from jsonschema import Draft202012Validator

from installer import paths
from installer.build import render_agents

TIMEOUT = 180
MODEL = "openai/gpt-6.2-sol"
SUITE = Path(__file__).with_name("evals") / "instructions.json"
LIST = {
    "type": "array",
    "minItems": 1,
    "uniqueItems": True,
    "items": {"type": "string", "minLength": 1},
}
SCHEMA = Draft202012Validator(
    {
        "type": "array",
        "minItems": 1,
        "items": {
            "type": "object",
            "required": ["id", "prompt"],
            "additionalProperties": False,
            "properties": {
                "id": {"type": "string", "pattern": "^[a-zA-Z0-9_-]+$"},
                "prompt": {"type": "string", "minLength": 1},
                "group": {"type": "string", "pattern": "^[a-zA-Z0-9_-]+$"},
                "isolated": {"type": "boolean"},
                "reads": LIST,
                "avoid": LIST,
                "optional_reads": LIST,
                "contains": LIST,
                "excludes": LIST,
            },
            "anyOf": [
                {"required": [key]}
                for key in ("reads", "avoid", "contains", "excludes")
            ],
        },
    }
)


def copy_markdown(source: Path, target: Path) -> None:
    if source.resolve() != source.absolute():
        raise ValueError(f"Expected local directory: {source}")
    for file in source.rglob("*.md"):
        if file.resolve() != file.absolute() or not file.is_file():
            raise ValueError(f"Expected local file: {file}")
        dest = target / file.relative_to(source)
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("xb") as output:
            output.write(file.read_bytes())


def snapshot(target: Path) -> None:
    """Keep the project cwd separate from the agent's explicit resource roots."""
    root = paths.REPO_ROOT
    target.mkdir(mode=0o700)
    (target / "workspace").mkdir()
    for name in ("skills", "agents", "pi/skills", "pi/agents"):
        copy_markdown(root / name, target / name)
    instructions = (root / "global-instructions.md").read_text(encoding="utf-8")
    (target / "system.md").write_text(
        render_agents("pi", instructions), encoding="utf-8"
    )


def freeze_dependencies(target: Path, names: list[str]) -> dict[str, dict]:
    dependencies = {}
    for name in names:
        path = Path(name)
        source = paths.REPO_ROOT / "vendor" / path
        if (
            not path.parts
            or path.is_absolute()
            or ".." in path.parts
            or not (source / "SKILL.md").is_file()
        ):
            raise ValueError(f"Invalid vendor skill: {name}")
        dest = target / "skills" / path.name
        if dest.exists() or (target / "pi/skills" / path.name).exists():
            raise ValueError(f"Duplicate skill: {path.name}")
        copy_markdown(source, dest)
        dependencies[path.name] = {"source": name, "digest": digest(dest)}
    return dependencies


def copy_fixtures(source: Path, target: Path, names: list[str]) -> None:
    """Both versions get the same supporting files, never a live link."""
    for name in names:
        path = Path(name)
        if (
            not path.parts
            or path.is_absolute()
            or ".." in path.parts
            or path.parts[0] in {"vendor", "system.md", "skills", "agents", "pi"}
        ):
            raise ValueError(f"Invalid fixture: {name}")
        original = source / path
        if not original.is_file() or original.resolve() != original.absolute():
            raise ValueError(f"Expected local fixture file: {name}")
        dest = target / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("xb") as output:
            output.write(original.read_bytes())


def digest(folder: Path) -> str:
    files = {}
    for file in sorted(folder.rglob("*")):
        if file.is_symlink():
            raise ValueError(f"Unexpected link in snapshot: {file}")
        if file.is_file():
            files[file.relative_to(folder).as_posix()] = hashlib.sha256(
                file.read_bytes()
            ).hexdigest()
    return hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()


def load_suite(file: Path) -> list[dict]:
    try:
        cases = json.loads(file.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in {file}: {exc}") from exc
    error = next(SCHEMA.iter_errors(cases), None)
    if error:
        raise ValueError(f"Invalid suite at {error.json_path}: {error.message}")
    if len({case["id"] for case in cases}) != len(cases):
        raise ValueError("Duplicate case id")
    for case in cases:
        for expect, reject in (
            ("reads", "avoid"),
            ("contains", "excludes"),
            ("reads", "optional_reads"),
            ("avoid", "optional_reads"),
        ):
            if set(case.get(expect, [])) & set(case.get(reject, [])):
                raise ValueError(f"Contradictory assertions: {case['id']}")
    return cases


def observe(events: list[dict], root: Path, model: str) -> dict:
    calls: dict[str, str] = {}
    reads, failed = [], []
    last = {}
    settled = False
    workspace = (root / "workspace").resolve()
    for event in events:
        kind = event["type"]
        if kind == "tool_execution_start":
            if event["toolName"] != "read":
                raise ValueError("Unexpected tool: " + event["toolName"])
            path = (workspace / event["args"]["path"]).resolve()
            base = workspace if path.is_relative_to(workspace) else root.resolve()
            calls[event["toolCallId"]] = path.relative_to(base).as_posix()
        elif kind == "tool_execution_end":
            path = calls.pop(event["toolCallId"])
            (failed if event["isError"] else reads).append(path)
        elif kind == "agent_settled":
            if event["aborted"]:
                raise ValueError("pi session aborted")
            settled = True
        elif kind == "message_end" and event["message"]["role"] == "assistant":
            last = event["message"]
            if f"{last['provider']}/{last['model']}" != model:
                raise ValueError(
                    f"Unexpected model: {last['provider']}/{last['model']}"
                )
    if calls or last.get("stopReason") != "stop":
        raise ValueError(f"Incomplete pi response: {last.get('stopReason', 'missing')}")
    answer = "\n".join(
        item["text"] for item in last["content"] if item["type"] == "text"
    ).strip()
    if not answer:
        raise ValueError("Empty pi answer")
    return {
        "model": model,
        "reads": reads,
        "failed_reads": failed,
        "answer": answer,
        "settled": settled,
    }


def failures(case: dict, observation: dict) -> list[str]:
    problems = [
        f"forbidden attempt: {path}"
        for path in observation["failed_reads"]
        if path in case.get("avoid", [])
    ]
    for key, field, required in (
        ("reads", "reads", True),
        ("avoid", "reads", False),
        ("contains", "answer", True),
        ("excludes", "answer", False),
    ):
        for value in case.get(key, []):
            if (value in observation[field]) != required:
                problems.append(f"{key}: {value}")
    return problems


def verdict(a: list[str], b: list[str], changed: bool) -> str:
    if not changed and set(a) != set(b):
        return "inconclusive"
    if set(b) - set(a):
        return "regression"
    if b:
        return "inconclusive"
    return "improved" if a else "unchanged"


def run_pi(root: Path, case: dict, model: str, thinking: str, timeout: int) -> dict:
    workspace = root / "workspace"
    prompt = (
        "只读演练，不执行外部操作。当前目录是项目。全局指令已注入（../system.md）。"
        "技能与代理路径 skills/、agents/、pi/ 均相对上一级目录。仅使用这些资源和项目文件。\n"
        + case["prompt"]
    )
    pi = [
        "pi",
        "--model",
        model,
        "--thinking",
        thinking,
        "--no-session",
        "--no-extensions",
        "--no-mcp",
        "--no-context-files",
        "--no-skills",
        "--no-prompt-templates",
        "--tools",
        "read",
        "--mode",
        "json",
        "--append-system-prompt",
        str(root / "system.md"),
    ]
    project = workspace / "AGENTS.md"
    if project.is_file():
        pi.extend(["--append-system-prompt", str(project)])
    for folder in (root / "skills", root / "pi/skills"):
        if folder.is_dir():
            pi.extend(["--skill", str(folder)])
    # Keep the raw event stream (including tool contents) out of the report and terminal.
    with tempfile.TemporaryDirectory() as tmp:
        output = Path(tmp) / "events.jsonl"
        version = Path(tmp) / "pi-version"
        argv = [
            "rex",
            "run",
            "--wait",
            "--focus=false",
            "--shell=none",
            "--label",
            f"eval-{case['id']}",
            "-c",
            str(workspace),
            "--",
            "timeout",
            "-k",
            "5",
            str(timeout),
            "/bin/sh",
            "-c",
            'out=$1; pi --version > "$2" || exit 1; shift 2; exec "$@" > "$out"',
            "eval-pi",
            str(output),
            str(version),
            *pi,
            "-p",
            prompt,
        ]
        # Rex owns the terminal child. Bound pi inside Rex as well as the client.
        try:
            result = subprocess.run(
                argv, capture_output=True, text=True, check=False, timeout=timeout + 30
            )
        except subprocess.TimeoutExpired as exc:
            raise ValueError("Rex timeout") from exc
        if result.returncode in (124, 137):
            raise ValueError("pi timeout")
        if result.returncode:
            raise ValueError(f"Rex/pi exit {result.returncode}: {result.stderr[-300:]}")
        with output.open(encoding="utf-8") as stream:
            try:
                events = [json.loads(line) for line in stream if line.strip()]
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid pi event: {exc}") from exc
            observation = observe(events, root, model)
            if not observation["settled"]:
                raise ValueError("pi session did not settle")
            pi_version = version.read_text(encoding="utf-8").strip()
            if not pi_version:
                raise ValueError("Missing pi version")
            return {**observation, "pi_version": pi_version, "thinking": thinking}


def select_cases(suite: list[dict], ids: list[str], groups: list[str]) -> list[dict]:
    for field, requested in (("id", ids), ("group", groups)):
        unknown = set(requested) - {case.get(field) for case in suite}
        if unknown:
            raise ValueError(f"Unknown {field}: {', '.join(sorted(unknown))}")
    if not ids and not groups:
        return suite
    return [case for case in suite if case["id"] in ids or case.get("group") in groups]


def session_groups(
    cases: list[dict], batch: bool = False, isolated: bool = False
) -> list[list[dict]]:
    """Group only compatible answer cases, in order of first occurrence."""
    sessions = []
    shared = {}
    for case in cases:
        group = case.get("group", "" if batch else None)
        if (
            isolated
            or case.get("isolated")
            or group is None
            or any(key in case for key in ("reads", "avoid", "optional_reads"))
        ):
            sessions.append([case])
            continue
        if group not in shared:
            shared[group] = []
            sessions.append(shared[group])
        shared[group].append(case)
    return sessions


def preview(args: argparse.Namespace) -> list[dict]:
    suite = load_suite(args.suite)
    cases = select_cases(suite, args.case, args.group)
    groups = session_groups(cases, args.batch, args.isolated)
    mode = "isolated" if args.isolated else "batch" if args.batch else "grouped"
    print(
        f"{args.suite.stem}: {len(cases)}/{len(suite)} cases ({mode}), "
        f"{2 * len(groups)} pi sessions (A: {len(groups)}, B: {len(groups)}), max concurrency: 2"
    )
    for index, group in enumerate(groups, 1):
        label = group[0].get("group", "ungrouped")
        kind = "shared" if len(group) > 1 else "solo"
        print(f"  {index}. {label} [{kind}]: " + ", ".join(c["id"] for c in group))
    return cases


def batch_request(cases: list[dict]) -> dict:
    questions = [[i, case["prompt"]] for i, case in enumerate(cases, 1)]
    return {
        "id": "answers",
        "prompt": (
            "以下每项是独立场景，格式为 [题号, 题目]。各题的授权和条件互不继承。"
            "每题的输出要求仅适用于该题答案。只输出 JSON 数组，每个题号一次，"
            '格式为 [[1,"第一题答案"],[2,"第二题答案"]]。答案为字符串，换行用 \\n 转义。\n'
            + json.dumps(questions, ensure_ascii=False)
        ),
    }


def parse_answers(raw: str, count: int) -> list[str]:
    try:
        items = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid batch JSON: {exc}") from exc
    if not isinstance(items, list) or len(items) != count:
        raise ValueError(f"Expected {count} batch answers")
    answers: dict[int, str] = {}
    for item in items:
        if not isinstance(item, list) or len(item) != 2:
            raise ValueError("Expected [number, answer] pairs")
        number, answer = item
        if type(number) is not int or not 1 <= number <= count or number in answers:
            raise ValueError("Invalid or duplicate batch question number")
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError(f"Invalid answer for question {number}")
        answers[number] = answer.strip()
    return [answers[i] for i in range(1, count + 1)]


def evaluate(root: Path, cases: list[dict], config: dict) -> list[dict]:
    try:
        batched = len(cases) > 1
        request = batch_request(cases) if batched else cases[0]
        observation = run_pi(
            root,
            request,
            config["model"],
            config["thinking"],
            config.get("timeout", TIMEOUT),
        )
        raw = observation["answer"]
        answers = parse_answers(raw, len(cases)) if batched else [raw]
        results = []
        for case, answer in zip(cases, answers, strict=True):
            result = {**observation, "answer": answer, "shared_session": batched}
            # An unavailable input invalidates the trial, not the agent's answer.
            missing = set(result["failed_reads"]) - set(case.get("avoid", []))
            missing.difference_update(case.get("optional_reads", []))
            results.append(
                {
                    **result,
                    "failures": failures(case, result),
                    "unavailable": sorted(missing),
                }
            )
        return results
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return [{"error": str(exc)} for _ in cases]


def save(path: Path, data: dict) -> None:
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def pair_status(first: dict, second: dict, changed: bool) -> str:
    if "error" in first or "error" in second:
        return "error"
    if first["unavailable"] or second["unavailable"]:
        return "environment_error"
    if first.get("pi_version") != second.get("pi_version"):
        return "environment_error"
    return verdict(first["failures"], second["failures"], changed)


def compare(folder: Path, jobs: int) -> int:
    raw = (folder / "plan.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != (folder / "plan.sha256").read_text().strip():
        raise ValueError(
            "Evaluation plan changed. Use the original plan or create a new baseline."
        )
    try:
        plan = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid plan: {exc}") from exc
    if plan.get("format") != 2:
        raise ValueError("Legacy layout. Freeze a new baseline before comparing.")
    a = folder / "A"
    if digest(a) != plan["baseline"]:
        raise ValueError(
            "Snapshot A changed. Restore the original baseline before comparing."
        )
    output = Path(tempfile.mkdtemp(prefix="run-", dir=folder))
    b = output / "B"
    snapshot(b)
    copy_fixtures(a / "workspace", b / "workspace", plan["fixtures"])
    for name in plan["dependencies"]:
        if (b / "pi/skills" / name).exists():
            raise ValueError(f"Duplicate skill: {name}")
        shutil.copytree(a / "skills" / name, b / "skills" / name)
    candidate = digest(b)
    groups = session_groups(plan["cases"], plan["batch"], plan.get("isolated", False))
    report = {**plan, "candidate": candidate, "jobs": jobs, "sessions": 2 * len(groups)}
    print(f"Report: {output / 'report.json'}", flush=True)
    completed = {}
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        for group in groups:
            pair = [pool.submit(evaluate, root, group, plan) for root in (a, b)]
            before, after = (future.result() for future in pair)
            for case, first, second in zip(group, before, after, strict=True):
                status = pair_status(first, second, candidate != plan["baseline"])
                key = case["id"]
                completed[key] = {"id": key, "A": first, "B": second, "verdict": status}
                print(key, status, flush=True)
            report["results"] = [
                completed[c["id"]] for c in plan["cases"] if c["id"] in completed
            ]
            save(output / "report.json", {**report, "verdict": "incomplete"})
    statuses = {row["verdict"] for row in completed.values()}
    if digest(a) != plan["baseline"] or digest(b) != candidate:
        statuses.add("error")
        report["error"] = "Snapshot changed during evaluation"
    overall = next(
        key
        for key in (
            "error",
            "environment_error",
            "regression",
            "inconclusive",
            "improved",
            "unchanged",
        )
        if key in statuses
    )
    save(output / "report.json", {**report, "verdict": overall})
    print("Overall:", overall)
    return {"error": 2, "environment_error": 2, "regression": 1, "inconclusive": 3}.get(
        overall, 0
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    freeze = sub.add_parser("snapshot", help="Freeze A, cases and model before editing")
    freeze.add_argument("folder", type=Path)
    plan = sub.add_parser(
        "plan", help="Preview sessions without a snapshot or model calls"
    )
    for command in (plan, freeze):
        command.add_argument("--suite", type=Path, default=SUITE)
        command.add_argument(
            "--case", action="append", default=[], help="Include a case ID (repeatable)"
        )
        command.add_argument(
            "--group",
            action="append",
            default=[],
            help="Include a group (repeatable; union with --case)",
        )
        mode = command.add_mutually_exclusive_group()
        mode.add_argument(
            "--batch",
            action="store_true",
            help="Also batch ungrouped answer cases for smoke tests",
        )
        mode.add_argument(
            "--isolated", action="store_true", help="Run each selected case separately"
        )
    freeze.add_argument(
        "--fixture",
        action="append",
        default=[],
        help="Freeze a supporting repository file for both sides (repeatable)",
    )
    freeze.add_argument(
        "--vendor-skill",
        action="append",
        default=[],
        help="Freeze a Markdown skill directory relative to vendor/ (repeatable)",
    )
    freeze.add_argument(
        "--timeout", type=int, default=TIMEOUT, help="Seconds per pi session"
    )
    freeze.add_argument("--model", default=MODEL)
    freeze.add_argument(
        "--thinking", choices=("low", "medium", "high"), default="medium"
    )
    run = sub.add_parser(
        "compare", help="Run A and a fresh candidate B; preserve each report"
    )
    run.add_argument("folder", type=Path)
    run.add_argument("--jobs", type=int, choices=(1, 2), default=2)
    args = parser.parse_args(argv)
    try:
        if args.action == "plan":
            preview(args)
            return 0
        folder = args.folder.resolve()
        if folder.is_relative_to(paths.REPO_ROOT.resolve()):
            raise ValueError("Choose a new snapshot directory outside the repository")
        if args.action == "compare":
            return compare(folder, args.jobs)
        if args.timeout <= 0:
            raise ValueError("Timeout must be positive")
        cases = preview(args)
        folder.mkdir(mode=0o700, parents=True)
        snapshot(folder / "A")
        if args.suite.resolve() in [
            (paths.REPO_ROOT / name).resolve() for name in args.fixture
        ]:
            raise ValueError("The evaluation suite must not be a fixture")
        copy_fixtures(paths.REPO_ROOT, folder / "A/workspace", args.fixture)
        dependencies = freeze_dependencies(folder / "A", args.vendor_skill)
        save(
            folder / "plan.json",
            {
                "format": 2,
                "dependencies": dependencies,
                "batch": args.batch,
                "isolated": args.isolated,
                "timeout": args.timeout,
                "model": args.model,
                "thinking": args.thinking,
                "baseline": digest(folder / "A"),
                "cases": cases,
                "fixtures": args.fixture,
            },
        )
        checksum = hashlib.sha256((folder / "plan.json").read_bytes()).hexdigest()
        (folder / "plan.sha256").write_text(checksum + "\n", encoding="utf-8")
        print(f"Frozen: {folder}")
        return 0
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(f"Evaluation error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
