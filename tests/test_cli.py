import os
import subprocess
import sys
from collections import Counter

import pytest

import parquetscope.capture as capture_module
from parquetscope.cli import main
from parquetscope.models import load_artifact_file


@pytest.mark.parametrize("alias", ["same", "relative", "symlink", "hardlink"])
def test_capture_refuses_output_alias_of_input(parquet, tmp_path, alias):
    original = parquet.read_bytes()
    output = parquet
    if alias == "relative":
        output_argument = f"./{parquet.name}"
    else:
        if alias == "symlink":
            output = tmp_path / "output.json"
            output.symlink_to(parquet)
        elif alias == "hardlink":
            output = tmp_path / "output.json"
            output.hardlink_to(parquet)
        output_argument = str(output)
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "parquetscope.cli",
            "capture",
            str(parquet),
            "--sql",
            "SELECT sum(id) FROM input",
            "--output",
            output_argument,
        ],
        cwd=tmp_path,
        env={**os.environ, "PARQUETSCOPE_HOME": str(tmp_path / "no-extensions")},
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert result.returncode == 1
    assert "Output must not refer to the input Parquet file" in result.stderr
    assert parquet.read_bytes() == original
    assert output.read_bytes() == original


def test_capture_writes_distinct_artifact_and_preserves_input(parquet, tmp_path, httpfs):
    original = parquet.read_bytes()
    output = tmp_path / "capture.json"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "parquetscope.cli",
            "capture",
            str(parquet),
            "--sql",
            "SELECT sum(id) FROM input",
            "--output",
            str(output),
        ],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert result.returncode == 0, result.stderr
    run = load_artifact_file(output)
    assert run.sql_status == "succeeded" and run.capture.complete
    assert parquet.read_bytes() == original


@pytest.fixture(params=["file", "manifest"])
def capture_cli(request, parquet, hive_set, monkeypatch):
    inputs = [str(parquet)] if request.param == "file" else ["--manifest", str(hive_set)]

    def invoke(output, *options, sql="SELECT sum(id) FROM input"):
        monkeypatch.setattr(
            sys,
            "argv",
            ["parquetscope", "capture", *inputs, "--sql", sql, "--output", str(output), *options],
        )
        main()

    return invoke


def test_capture_checks_inclusive_byte_budget(capture_cli, tmp_path, capsys, httpfs):
    baseline = tmp_path / "baseline.json"
    capture_cli(baseline)
    status = capsys.readouterr()
    assert status.out == f"SQL succeeded; capture complete=True; {baseline}\n"
    assert not status.err
    written = int(load_artifact_file(baseline).metrics.server_written_bytes)
    assert written > 0

    for limit in (written + 1, written):
        output = tmp_path / f"capture-{limit}.json"
        capture_cli(output, "--max-server-written-bytes", str(limit))
        run = load_artifact_file(output)
        assert run.sql_status == "succeeded" and run.capture.complete
        assert int(run.metrics.server_written_bytes) == written
        assert not capsys.readouterr().err

    limit = written - 1
    output = tmp_path / "over-budget.json"
    with pytest.raises(SystemExit) as exit_info:
        capture_cli(output, "--max-server-written-bytes", str(limit))
    assert exit_info.value.code == 1
    run = load_artifact_file(output)
    assert run.sql_status == "succeeded" and run.capture.complete
    assert not run.errors and int(run.metrics.server_written_bytes) == written
    assert capsys.readouterr().err == (
        f"parquetscope: server_written_bytes {written} exceeds limit {limit}. "
        f"Artifact saved to {output}\n"
    )


@pytest.mark.parametrize("option", ["--max", "--max-"])
def test_capture_preserves_byte_budget_abbreviations(option, capture_cli, tmp_path, capsys, httpfs):
    output = tmp_path / "over-budget.json"
    with pytest.raises(SystemExit) as exit_info:
        capture_cli(output, option, "0")
    assert exit_info.value.code == 1
    written = load_artifact_file(output).metrics.server_written_bytes
    assert f"server_written_bytes {written} exceeds limit 0" in capsys.readouterr().err


def test_capture_checks_inclusive_request_budget(capture_cli, tmp_path, capsys, httpfs):
    baseline = tmp_path / "baseline.json"
    capture_cli(baseline)
    run = load_artifact_file(baseline)
    server = Counter((o.file_id, o.method) for o in run.server_observations)
    for file in run.metrics.files:
        assert file.get_count == server[file.file_id, "GET"]
        assert file.head_count == server[file.file_id, "HEAD"]
    count = len(run.server_observations)
    assert run.metrics.get_count + run.metrics.head_count == count > 0
    byte_limit = run.metrics.server_written_bytes

    output = tmp_path / "at-limit.json"
    capture_cli(output, "--max-requests", str(count), "--max-server-written-bytes", byte_limit)
    metrics = load_artifact_file(output).metrics
    assert metrics.get_count + metrics.head_count == count
    assert not capsys.readouterr().err

    output = tmp_path / "over-limit.json"
    with pytest.raises(SystemExit) as exit_info:
        capture_cli(
            output, "--max-requests", str(count - 1), "--max-server-written-bytes", byte_limit
        )
    assert exit_info.value.code == 1
    run = load_artifact_file(output)
    assert run.sql_status == "succeeded" and run.capture.complete and not run.errors
    assert run.metrics.get_count + run.metrics.head_count == count
    assert run.metrics.server_written_bytes == byte_limit
    assert capsys.readouterr().err == (
        f"parquetscope: request count {count} exceeds limit {count - 1}. "
        f"Artifact saved to {output}\n"
    )


@pytest.mark.parametrize("both", [False, True])
def test_capture_zero_request_budget(both, capture_cli, tmp_path, capsys, httpfs):
    output = tmp_path / "zero.json"
    options = ["--max-server-written-bytes", "0"] if both else []
    with pytest.raises(SystemExit) as exit_info:
        capture_cli(output, "--max-requests", "0", *options)
    assert exit_info.value.code == 1
    metrics = load_artifact_file(output).metrics
    count = metrics.get_count + metrics.head_count
    assert count > 0 and int(metrics.server_written_bytes) > 0
    error = capsys.readouterr().err
    assert f"request count {count} exceeds limit 0" in error
    assert (f"server_written_bytes {metrics.server_written_bytes} exceeds limit 0" in error) == both
    assert str(output) in error


@pytest.mark.parametrize("option", ["--max-server-written-bytes", "--max-requests"])
@pytest.mark.parametrize("value", ["-1", "1.5", "invalid"])
def test_capture_rejects_invalid_budget(option, value, capture_cli, tmp_path, capsys):
    output = tmp_path / "invalid-budget.json"
    with pytest.raises(SystemExit) as exit_info:
        capture_cli(output, option, value)
    assert exit_info.value.code == 2
    assert f"argument {option}: expected a non-negative integer" in capsys.readouterr().err
    assert not output.exists()


def test_capture_sql_failure_takes_precedence(capture_cli, tmp_path, capsys, httpfs):
    output = tmp_path / "sql-failure.json"
    with pytest.raises(SystemExit) as exit_info:
        capture_cli(
            output,
            "--max-server-written-bytes",
            "0",
            "--max-requests",
            "0",
            sql="SELECT missing FROM input",
        )
    assert exit_info.value.code == 1
    run = load_artifact_file(output)
    assert run.sql_status == "failed" and run.capture.complete
    assert int(run.metrics.server_written_bytes) > 0
    assert run.metrics.get_count + run.metrics.head_count > 0
    error = capsys.readouterr().err
    assert "missing" in error
    assert error == f"parquetscope: {'; '.join(run.errors)}\n"


def test_incomplete_capture_takes_precedence(capture_cli, tmp_path, capsys, httpfs, monkeypatch):
    execute = capture_module._execute

    def incomplete_logs(*args, **kwargs):
        result = execute(*args, **kwargs)
        result["logs_complete"] = False
        return result

    monkeypatch.setattr(capture_module, "_execute", incomplete_logs)
    output = tmp_path / "incomplete.json"
    with pytest.raises(SystemExit) as exit_info:
        capture_cli(output, "--max-server-written-bytes", "0", "--max-requests", "0")
    assert exit_info.value.code == 1
    run = load_artifact_file(output)
    assert run.sql_status == "succeeded" and not run.capture.complete and not run.errors
    assert run.metrics.totals_scope == "observed_subset"
    assert int(run.metrics.server_written_bytes) > 0
    assert run.metrics.get_count + run.metrics.head_count > 0
    assert capsys.readouterr().err == "parquetscope: Incomplete or unreconciled HTTP observations\n"
