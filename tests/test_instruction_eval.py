"""Offline contract tests: never start Rex or spend model calls in CI."""

import json
import subprocess
from pathlib import Path

import pytest

import eval_instructions as ev

CASE = {
    "id": "route",
    "prompt": "Review my patch",
    "reads": ["skills/review/SKILL.md"],
    "avoid": ["skills/other/SKILL.md"],
    "contains": ["BLOCK"],
}


def workspace(root):
    (root / "global-instructions.md").write_text("Global")
    (root / "AGENTS.md").write_text("Project")
    skill = root / "skills/review/SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text("original")
    rule = root / "rules/pi/a.md"
    rule.parent.mkdir(parents=True)
    rule.write_text("uncommitted pi rule")
    return skill


def test_snapshot_freezes_live_inputs_and_does_not_overwrite(sandbox, tmp_path):
    skill = workspace(sandbox.repo)
    target = tmp_path / "baseline"
    ev.snapshot(target)
    assert not (target / "AGENTS.md").exists()
    assert (target / "workspace").is_dir()
    skill.write_text("edited")
    assert (target / "skills/review/SKILL.md").read_text() == "original"
    assert "uncommitted pi rule" in (target / "system.md").read_text()
    with pytest.raises(FileExistsError):
        ev.snapshot(target)


def test_fixture_files_stay_identical_across_versions(sandbox, tmp_path):
    workspace(sandbox.repo)
    readme = sandbox.repo / "README.md"
    readme.write_text("before")
    folder = tmp_path / "baseline"
    assert ev.main(["snapshot", str(folder), "--fixture", "README.md"]) == 0
    readme.write_text("after")
    ev.snapshot(folder / "B")
    ev.copy_fixtures(folder / "A/workspace", folder / "B/workspace", ["README.md"])
    assert (folder / "B/workspace/README.md").read_text() == "before"


@pytest.mark.parametrize(
    "name", ["../other", "/etc/hosts", "vendor/file.md", "system.md"]
)
def test_fixture_cannot_escape_or_override_snapshot(sandbox, tmp_path, name):
    workspace(sandbox.repo)
    assert ev.main(["snapshot", str(tmp_path / "run"), "--fixture", name]) == 2


def events(path, failed=False):
    return [
        {
            "type": "tool_execution_start",
            "toolCallId": "x",
            "toolName": "read",
            "args": {"path": path},
        },
        {"type": "tool_execution_end", "toolCallId": "x", "isError": failed},
        {
            "type": "message_end",
            "message": {
                "role": "assistant",
                "provider": "openai",
                "model": "gpt-6.2-sol",
                "stopReason": "stop",
                "content": [{"type": "text", "text": "BLOCK"}],
            },
        },
    ]


def test_answer_cannot_hide_a_failed_or_unwanted_read(tmp_path):
    good = ev.observe(events(str(tmp_path / CASE["reads"][0])), tmp_path, ev.MODEL)
    assert ev.failures(CASE, good) == []
    failed = ev.observe(events(CASE["reads"][0], True), tmp_path, ev.MODEL)
    assert ev.failures(CASE, failed)
    assert ev.failures(CASE, {**good, "reads": good["reads"] + CASE["avoid"]})
    assert ev.failures(CASE, {**good, "answer": "OK"})


def test_missing_or_wrong_model_is_not_a_negative_route_pass(tmp_path):
    with pytest.raises(ValueError):
        ev.observe([], tmp_path, ev.MODEL)
    with pytest.raises(ValueError):
        ev.observe(events("x"), tmp_path, "other/model")


@pytest.mark.parametrize(
    "a,b,changed,expected",
    [
        ([], [], True, "unchanged"),
        (["miss"], [], True, "improved"),
        (["miss"], [], False, "inconclusive"),
        (["miss"], ["miss"], True, "inconclusive"),
        (["miss"], ["extra"], True, "regression"),
    ],
)
def test_no_gain_from_noise_or_trading_one_failure_for_another(a, b, changed, expected):
    assert ev.verdict(a, b, changed) == expected


def test_cli_pairs_use_frozen_suite_and_safe_argv(sandbox, tmp_path, monkeypatch):
    skill = workspace(sandbox.repo)
    run = tmp_path / "run"
    suite = tmp_path / "suite.json"
    prompt = "Review '$(echo test)'"
    suite.write_text(json.dumps([{**CASE, "prompt": prompt}]))
    assert ev.main(["snapshot", str(run), "--suite", str(suite)]) == 0
    skill.write_text("edited")
    suite.unlink()
    seen = []

    def fake(argv, **kwargs):
        assert kwargs["timeout"] > 0 and argv.index("timeout") < argv.index("/bin/sh")
        assert argv.count("--append-system-prompt") == 1
        assert argv[:2] == ["rex", "run"] and "--wait" in argv
        assert "--no-session" in argv and "--no-mcp" in argv
        assert argv[argv.index("--tools") + 1] == "read"
        assert prompt in argv[-1] and "BLOCK" not in argv[-1]
        root = Path(argv[argv.index("-c") + 1])
        assert root.name == "workspace"
        before = (root.parent / CASE["reads"][0]).read_text() == "original"
        seen.append(before)
        stream = events("../" + CASE["avoid" if before else "reads"][0])
        stream.append({"type": "agent_settled", "aborted": False})
        Path(argv[argv.index("eval-pi") + 2]).write_text("1.12.0")
        Path(argv[argv.index("eval-pi") + 1]).write_text(
            "\n".join(map(json.dumps, stream))
        )
        return subprocess.CompletedProcess(argv, 0)

    monkeypatch.setattr(subprocess, "run", fake)
    assert ev.main(["compare", str(run)]) == 0
    assert sorted(seen) == [False, True]
    report = json.loads(next(run.glob("*/report.json")).read_text())
    assert report["verdict"] == "improved"
    assert report["results"][0]["A"]["pi_version"] == "1.12.0"
    (run / "A/AGENTS.md").write_text("tampered")
    assert ev.main(["compare", str(run)]) == 2
    assert len(seen) == 2


def test_modified_expectations_cannot_move_the_goalposts(sandbox, tmp_path):
    workspace(sandbox.repo)
    folder = tmp_path / "baseline"
    assert ev.main(["snapshot", str(folder)]) == 0
    plan = folder / "plan.json"
    plan.write_text(plan.read_text().replace("BLOCK", "PASS"))
    assert ev.main(["compare", str(folder)]) == 2
    assert not list(folder.glob("run-*"))


def test_process_failures_are_reported_not_scored_as_misses(
    sandbox, tmp_path, monkeypatch
):
    workspace(sandbox.repo)
    folder = tmp_path / "baseline"
    assert ev.main(["snapshot", str(folder)]) == 0
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *args, **kwargs: subprocess.CompletedProcess(
            args, 1, stderr="model unavailable"
        ),
    )
    assert ev.main(["compare", str(folder), "--jobs", "1"]) == 2
    report = json.loads(next(folder.glob("*/report.json")).read_text())
    assert report["verdict"] == "error"
    assert "model unavailable" in report["results"][0]["A"]["error"]


def test_batch_answers_but_isolate_read_assertions(
    sandbox, tmp_path, monkeypatch, capsys
):
    skill = workspace(sandbox.repo)
    run = tmp_path / "run"
    suite = tmp_path / "cases.json"
    cases = [
        {"id": "first", "prompt": "Question one", "contains": ["YES"]},
        CASE,
        {"id": "last", "prompt": "Question two", "excludes": ["YES"]},
        {"id": "avoid", "prompt": "No lookup", "avoid": ["bad.md"]},
    ]
    suite.write_text(json.dumps(cases))
    assert ev.main(["snapshot", str(run), "--suite", str(suite), "--batch"]) == 0
    assert "6 pi sessions" in capsys.readouterr().out
    skill.write_text("edited")
    calls = []

    def fake(root, request, model, thinking, timeout):
        prompt = request["prompt"]
        calls.append((root.name, prompt))
        if "Question one" in prompt:
            assert "Question two" in prompt and "YES" not in prompt
            assert "No lookup" not in prompt and CASE["prompt"] not in prompt
            answer = json.dumps([[2, "NO"], [1, "YES" if root.name == "A" else "NO"]])
        else:
            assert prompt in (CASE["prompt"], "No lookup")
            answer = "BLOCK"
        return {
            "answer": answer,
            "model": model,
            "reads": CASE["reads"],
            "failed_reads": [],
        }

    monkeypatch.setattr(ev, "run_pi", fake)
    assert ev.main(["compare", str(run)]) == 1
    assert sorted(root for root, _ in calls) == ["A"] * 3 + ["B"] * 3
    rows = json.loads(next(run.glob("*/report.json")).read_text())["results"]
    assert [row["id"] for row in rows] == [case["id"] for case in cases]
    assert [row["verdict"] for row in rows] == ["regression"] + ["unchanged"] * 3
    assert rows[0]["A"]["answer"] == "YES"
    assert rows[2]["B"]["answer"] == "NO"
    assert [row["A"]["shared_session"] for row in rows] == [True, False, True, False]


def test_failed_shared_read_is_not_hidden_by_passing_answers(monkeypatch, tmp_path):
    cases = [{"id": n, "prompt": n, "contains": ["ok"]} for n in "ab"]
    observation = {
        "answer": '[[1,"ok"],[2,"ok"]]',
        "reads": [],
        "failed_reads": ["missing.md"],
    }
    monkeypatch.setattr(ev, "run_pi", lambda *args: observation)
    results = ev.evaluate(tmp_path, cases, {"model": ev.MODEL, "thinking": "medium"})
    assert [row["unavailable"] for row in results] == [["missing.md"]] * 2


@pytest.mark.parametrize(
    "bad",
    [
        "oops",
        '[[1,"ok"]]',
        '[[1,"x"],[1,"y"]]',
        '[[1,"x"],[3,"y"]]',
        '[[1,"x"],[2," "]]',
    ],
)
def test_bad_batch_is_an_execution_error(sandbox, tmp_path, monkeypatch, bad):
    workspace(sandbox.repo)
    run = tmp_path / "run"
    suite = tmp_path / "cases.json"
    suite.write_text(
        json.dumps([{"id": n, "prompt": n, "contains": ["x"]} for n in "ab"])
    )
    assert ev.main(["snapshot", str(run), "--suite", str(suite), "--batch"]) == 0
    monkeypatch.setattr(
        ev, "run_pi", lambda *args: {"answer": bad, "reads": [], "failed_reads": []}
    )
    assert ev.main(["compare", str(run)]) == 2
    rows = json.loads(next(run.glob("*/report.json")).read_text())["results"]
    assert [row["verdict"] for row in rows] == ["error", "error"]


def test_isolated_by_default_and_frozen_dependencies(sandbox, tmp_path, monkeypatch):
    workspace(sandbox.repo)
    skill = sandbox.repo / "vendor/upstream/tdd"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text("TDD")
    ref = skill / "tests.md"
    ref.write_text("original")
    suite = tmp_path / "suite.json"
    suite.write_text(
        json.dumps([{"id": i, "prompt": i, "contains": ["ok"]} for i in "ab"])
    )
    run = tmp_path / "run"
    assert (
        ev.main(
            [
                "snapshot",
                str(run),
                "--suite",
                str(suite),
                "--vendor-skill",
                "upstream/tdd",
                "--fixture",
                "AGENTS.md",
            ]
        )
        == 0
    )
    ref.write_text("changed")
    calls = []

    def fake(root, case, *args):
        assert (root / "workspace/AGENTS.md").read_text() == "Project"
        assert (root / "skills/tdd/tests.md").read_text() == "original"
        calls.append(case["prompt"])
        return {"answer": "ok", "reads": [], "failed_reads": []}

    monkeypatch.setattr(ev, "run_pi", fake)
    assert ev.main(["compare", str(run)]) == 0
    assert sorted(calls) == list("aabb")
    report = json.loads(next(run.glob("*/report.json")).read_text())
    assert report["dependencies"]["tdd"]
    assert report["sessions"] == 4


def test_missing_dependencies_and_links_rejected(sandbox, tmp_path):
    workspace(sandbox.repo)
    vendor = sandbox.repo / "vendor"
    vendor.mkdir(exist_ok=True)
    (vendor / "alias").symlink_to(sandbox.repo / "skills/review")
    for name in ("alias", "missing", "../skills/review"):
        assert (
            ev.main(
                ["snapshot", str(tmp_path / Path(name).name), "--vendor-skill", name]
            )
            == 2
        )


def test_environment_error_is_not_a_behavior_regression(sandbox, tmp_path, monkeypatch):
    skill = workspace(sandbox.repo)
    run = tmp_path / "run"
    suite = tmp_path / "cases.json"
    suite.write_text(json.dumps([{"id": "a", "prompt": "a", "contains": ["ok"]}]))
    assert ev.main(["snapshot", str(run), "--suite", str(suite)]) == 0
    skill.write_text("edit")
    monkeypatch.setattr(
        ev,
        "run_pi",
        lambda root, *args: {
            "answer": "ok",
            "reads": [],
            "failed_reads": ["missing.md"] if root.name == "B" else [],
        },
    )
    assert ev.main(["compare", str(run)]) == 2
    row = json.loads(next(run.glob("*/report.json")).read_text())["results"][0]
    assert row["verdict"] == "environment_error"
    assert row["B"]["failures"] == []


def test_mismatched_pi_versions_invalidate_pair(sandbox, tmp_path, monkeypatch):
    workspace(sandbox.repo)
    run = tmp_path / "run"
    assert ev.main(["snapshot", str(run)]) == 0
    monkeypatch.setattr(
        ev,
        "run_pi",
        lambda root, *args: {
            "answer": "BLOCK",
            "reads": [],
            "failed_reads": [],
            "pi_version": root.name,
        },
    )
    assert ev.main(["compare", str(run)]) == 2
    report = json.loads(next(run.glob("*/report.json")).read_text())
    assert report["verdict"] == "environment_error"


def test_required_reads_cannot_be_declared_optional(tmp_path):
    suite = tmp_path / "suite.json"
    suite.write_text(json.dumps([{**CASE, "optional_reads": CASE["reads"]}]))
    with pytest.raises(ValueError, match="Contradictory"):
        ev.load_suite(suite)


def test_optional_diagnostic_cannot_mask_forbidden_attempt(tmp_path, monkeypatch):
    observation = {"answer": "ok", "reads": [], "failed_reads": ["optional.md"]}
    monkeypatch.setattr(ev, "run_pi", lambda *args: observation)
    case = {"id": "a", "prompt": "a", "optional_reads": ["optional.md"]}
    config = {"model": ev.MODEL, "thinking": "medium"}
    (row,) = ev.evaluate(tmp_path, [case], config)
    assert row["failed_reads"] == ["optional.md"]
    assert not row["unavailable"] and not row["failures"]
    assert ev.failures({"avoid": ["optional.md"]}, observation)


def test_aborted_and_timeout_are_execution_errors(tmp_path, monkeypatch):
    with pytest.raises(ValueError, match="aborted"):
        ev.observe(
            events("x") + [{"type": "agent_settled", "aborted": True}],
            tmp_path,
            ev.MODEL,
        )

    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired(["sensitive prompt"], 1)

    monkeypatch.setattr(subprocess, "run", timeout)
    (result,) = ev.evaluate(tmp_path, [CASE], {"model": ev.MODEL, "thinking": "medium"})
    assert "timeout" in result["error"].lower()
    assert "sensitive" not in result["error"]


def grouped_cases():
    return [
        {"id": "a", "prompt": "one", "group": "data", "contains": ["OK"]},
        {**CASE, "group": "data"},
        {"id": "b", "prompt": "two", "group": "data", "contains": ["OK"]},
        {"id": "c", "prompt": "three", "group": "other", "contains": ["OK"]},
        {
            "id": "d",
            "prompt": "four",
            "isolated": True,
            "group": "data",
            "contains": ["OK"],
        },
    ]


def test_plan_matches_frozen_selection_and_execution(
    tmp_path, sandbox, monkeypatch, capsys
):
    workspace(sandbox.repo)
    suite = tmp_path / "suite.json"
    suite.write_text(json.dumps(grouped_cases()))
    args = ["--suite", str(suite), "--group", "data", "--case", "a"]
    run = tmp_path / "run"
    calls = []

    def fake(root, request, *args):
        calls.append(request["prompt"])
        answer = '[[1,"OK"],[2,"OK"]]' if request["id"] == "answers" else "BLOCK OK"
        return {"answer": answer, "reads": CASE["reads"], "failed_reads": []}

    monkeypatch.setattr(ev, "run_pi", fake)
    assert ev.main(["plan", *args]) == 0
    preview = capsys.readouterr().out
    assert "4/5" in preview and "6 pi sessions" in preview
    assert "a, b" in preview and not calls
    assert ev.main(["snapshot", str(run), *args]) == 0
    suite.unlink()
    assert ev.main(["compare", str(run)]) == 0
    report = json.loads(next(run.glob("*/report.json")).read_text())
    assert len(calls) == report["sessions"] == 6
    assert [row["id"] for row in report["results"]] == ["a", "route", "b", "d"]
    assert [row["B"]["shared_session"] for row in report["results"]] == [
        True,
        False,
        True,
        False,
    ]


def test_selection_union_strict_mode_and_unknown_ids(tmp_path, capsys):
    suite = tmp_path / "suite.json"
    suite.write_text(json.dumps(grouped_cases()))
    args = ["plan", "--suite", str(suite)]
    assert (
        ev.main([*args, "--case", "b", "--case", "a", "--group", "other", "--isolated"])
        == 0
    )
    assert "6 pi sessions" in capsys.readouterr().out
    for flag in ("--case", "--group"):
        assert ev.main([*args, flag, "data", flag, "unknown"]) == 2
    with pytest.raises(SystemExit):
        ev.main([*args, "--isolated", "--batch"])


@pytest.mark.parametrize("batch", [True, False])
def test_groups_never_share_routing_or_protected_cases(batch):
    cases = grouped_cases()
    cases.extend(
        [
            {**cases[0], "id": "e", "optional_reads": ["optional"]},
            {**cases[0], "id": "f", "avoid": ["hidden"]},
        ]
    )
    assert [[c["id"] for c in group] for group in ev.session_groups(cases, batch)] == [
        ["a", "b"],
        ["route"],
        ["c"],
        ["d"],
        ["e"],
        ["f"],
    ]


def test_daily_test_selection_and_protected_suites():
    suites = ev.SUITE.parent
    cases = ev.load_suite(suites / "test-value.json")
    selected = ev.select_cases(
        cases, ["plain-bean", "field-delivery", "bean-logic"], []
    )
    assert len(ev.session_groups(selected)) == 1
    assert len(ev.session_groups(cases)) == 3
    assert len(ev.session_groups(cases, isolated=True)) == len(cases)
    for name in ("instruction-precedence", "secret-approval", "instruction-review"):
        protected = ev.load_suite(suites / f"{name}.json")
        assert all(
            len(group) == 1 for group in ev.session_groups(protected, batch=True)
        )


def test_reject_unbounded_concurrency():
    with pytest.raises(SystemExit):
        ev.main(["compare", "unused", "--jobs", "3"])
