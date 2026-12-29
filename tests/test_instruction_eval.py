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
    ev.copy_fixtures(folder / "A", folder / "B", ["README.md"])
    assert (folder / "B/README.md").read_text() == "before"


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
        assert argv[:2] == ["rex", "run"] and "--wait" in argv
        assert "--no-session" in argv and "--no-mcp" in argv
        assert argv[argv.index("--tools") + 1] == "read"
        assert prompt in argv[-1] and "BLOCK" not in argv[-1]
        root = Path(argv[argv.index("-c") + 1])
        before = (root / CASE["reads"][0]).read_text() == "original"
        seen.append(before)
        stream = events(CASE["avoid" if before else "reads"][0])
        Path(argv[argv.index("eval-pi") + 1]).write_text(
            "\n".join(map(json.dumps, stream))
        )
        return subprocess.CompletedProcess(argv, 0)

    monkeypatch.setattr(subprocess, "run", fake)
    assert ev.main(["compare", str(run)]) == 0
    assert sorted(seen) == [False, True]
    report = json.loads(next(run.glob("*/report.json")).read_text())
    assert report["verdict"] == "improved"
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
    assert ev.main(["snapshot", str(run), "--suite", str(suite)]) == 0
    assert "6 pi sessions" in capsys.readouterr().out
    skill.write_text("edited")
    calls = []

    def fake(root, request, model, thinking):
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
    assert [row["failures"] for row in results] == [["failed read: missing.md"]] * 2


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
    assert ev.main(["snapshot", str(run), "--suite", str(suite)]) == 0
    monkeypatch.setattr(
        ev, "run_pi", lambda *args: {"answer": bad, "reads": [], "failed_reads": []}
    )
    assert ev.main(["compare", str(run)]) == 2
    rows = json.loads(next(run.glob("*/report.json")).read_text())["results"]
    assert [row["verdict"] for row in rows] == ["error", "error"]


def test_reject_unbounded_concurrency():
    with pytest.raises(SystemExit):
        ev.main(["compare", "unused", "--jobs", "3"])
