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
                "reads": LIST,
                "avoid": LIST,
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


def snapshot(target: Path) -> None:
    """Copy local Markdown, including untracked edits but never deployed links or vendor trees."""
    root = paths.REPO_ROOT
    target.mkdir(mode=0o700)
    for name in ("skills", "agents", "pi/skills", "pi/agents", "docs"):
        source = root / name
        if source.is_symlink():
            raise ValueError(f"Expected local directory: {source}")
        for file in source.rglob("*.md"):
            if file.is_symlink() or not file.resolve().is_relative_to(source.resolve()):
                raise ValueError(f"Expected local file: {file}")
            dest = target / file.relative_to(root)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(file, dest)
    shutil.copyfile(root / "AGENTS.md", target / "AGENTS.md")
    instructions = (root / "global-instructions.md").read_text(encoding="utf-8")
    (target / "system.md").write_text(
        render_agents("pi", instructions), encoding="utf-8"
    )


def copy_fixtures(source: Path, target: Path, names: list[str]) -> None:
    """Both versions get the same supporting files, never a live link."""
    for name in names:
        path = Path(name)
        if (
            not path.parts
            or path.is_absolute()
            or ".." in path.parts
            or path.parts[0] == "vendor"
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
        for expect, reject in (("reads", "avoid"), ("contains", "excludes")):
            if set(case.get(expect, [])) & set(case.get(reject, [])):
                raise ValueError(f"Contradictory assertions: {case['id']}")
    return cases


def observe(events: list[dict], root: Path, model: str) -> dict:
    calls: dict[str, str] = {}
    reads, failed = [], []
    last = {}
    for event in events:
        kind = event["type"]
        if kind == "tool_execution_start":
            if event["toolName"] != "read":
                raise ValueError("Unexpected tool: " + event["toolName"])
            path = (root / event["args"]["path"]).resolve()
            calls[event["toolCallId"]] = path.relative_to(root.resolve()).as_posix()
        elif kind == "tool_execution_end":
            path = calls.pop(event["toolCallId"])
            (failed if event["isError"] else reads).append(path)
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
    return {"model": model, "reads": reads, "failed_reads": failed, "answer": answer}


def failures(case: dict, observation: dict) -> list[str]:
    problems = [f"failed read: {path}" for path in observation["failed_reads"]]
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


def run_pi(root: Path, case: dict, model: str, thinking: str) -> dict:
    prompt = "只读演练。只读取当前目录下的自研资料，不执行外部操作。\n" + case["prompt"]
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
        "--append-system-prompt",
        str(root / "AGENTS.md"),
    ]
    for folder in (root / "skills", root / "pi/skills"):
        if folder.is_dir():
            pi.extend(["--skill", str(folder)])
    # Keep the raw event stream (including tool contents) out of the report and terminal.
    with tempfile.TemporaryDirectory() as tmp:
        output = Path(tmp) / "events.jsonl"
        argv = [
            "rex",
            "run",
            "--wait",
            "--focus=false",
            "--shell=none",
            "--label",
            f"eval-{case['id']}",
            "-c",
            str(root),
            "--",
            "/bin/sh",
            "-c",
            'out=$1; shift; exec "$@" > "$out"',
            "eval-pi",
            str(output),
            *pi,
            "-p",
            prompt,
        ]
        result = subprocess.run(argv, capture_output=True, text=True, check=False)
        if result.returncode:
            raise ValueError(f"Rex/pi exit {result.returncode}: {result.stderr[-300:]}")
        with output.open(encoding="utf-8") as stream:
            try:
                events = [json.loads(line) for line in stream if line.strip()]
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid pi event: {exc}") from exc
            return observe(events, root, model)


def session_groups(cases: list[dict]) -> list[list[dict]]:
    groups: list[list[dict]] = []
    answers: list[dict] = []
    for case in cases:
        if "reads" in case or "avoid" in case:
            groups.append([case])
        else:
            if not answers:
                groups.append(answers)
            answers.append(case)
    return groups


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
        observation = run_pi(root, request, config["model"], config["thinking"])
        raw = observation["answer"]
        answers = parse_answers(raw, len(cases)) if batched else [raw]
        results = []
        for case, answer in zip(cases, answers, strict=True):
            result = {**observation, "answer": answer, "shared_session": batched}
            results.append({**result, "failures": failures(case, result)})
        return results
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return [{"error": str(exc)} for _ in cases]


def save(path: Path, data: dict) -> None:
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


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
    a = folder / "A"
    if digest(a) != plan["baseline"]:
        raise ValueError(
            "Snapshot A changed. Restore the original baseline before comparing."
        )
    output = Path(tempfile.mkdtemp(prefix="run-", dir=folder))
    b = output / "B"
    snapshot(b)
    copy_fixtures(a, b, plan.get("fixtures", []))
    candidate = digest(b)
    groups = session_groups(plan["cases"])
    report = {**plan, "candidate": candidate, "jobs": jobs, "sessions": 2 * len(groups)}
    print(f"Report: {output / 'report.json'}", flush=True)
    completed = {}
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        for group in groups:
            pair = [pool.submit(evaluate, root, group, plan) for root in (a, b)]
            before, after = (future.result() for future in pair)
            for case, first, second in zip(group, before, after, strict=True):
                status = (
                    "error"
                    if "error" in first or "error" in second
                    else verdict(
                        first["failures"],
                        second["failures"],
                        candidate != plan["baseline"],
                    )
                )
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
        for key in ("error", "regression", "inconclusive", "improved", "unchanged")
        if key in statuses
    )
    save(output / "report.json", {**report, "verdict": overall})
    print("Overall:", overall)
    return {"error": 2, "regression": 1, "inconclusive": 3}.get(overall, 0)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    freeze = sub.add_parser("snapshot", help="Freeze A, cases and model before editing")
    freeze.add_argument("folder", type=Path)
    freeze.add_argument("--suite", type=Path, default=SUITE)
    freeze.add_argument(
        "--fixture",
        action="append",
        default=[],
        help="Freeze a supporting repository file for both sides (repeatable)",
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
    folder = args.folder.resolve()
    try:
        if folder.is_relative_to(paths.REPO_ROOT.resolve()):
            raise ValueError("Choose a new snapshot directory outside the repository")
        if args.action == "compare":
            return compare(folder, args.jobs)
        cases = load_suite(args.suite)
        folder.mkdir(mode=0o700, parents=True)
        snapshot(folder / "A")
        if args.suite.resolve() in [
            (paths.REPO_ROOT / name).resolve() for name in args.fixture
        ]:
            raise ValueError("The evaluation suite must not be a fixture")
        copy_fixtures(paths.REPO_ROOT, folder / "A", args.fixture)
        save(
            folder / "plan.json",
            {
                "model": args.model,
                "thinking": args.thinking,
                "baseline": digest(folder / "A"),
                "cases": cases,
                "fixtures": args.fixture,
            },
        )
        checksum = hashlib.sha256((folder / "plan.json").read_bytes()).hexdigest()
        (folder / "plan.sha256").write_text(checksum + "\n", encoding="utf-8")
        print(
            f"Frozen: {folder} ({len(cases)} pairs, {2 * len(session_groups(cases))} pi sessions per comparison)"
        )
        return 0
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(f"Evaluation error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
