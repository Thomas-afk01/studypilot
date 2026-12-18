"""Tests for CLI argument parsing and the seed runner."""

from __future__ import annotations

import pytest

from studypilot import cli, db


def test_build_parser_defaults():
    args = cli.build_parser().parse_args([])
    assert args.host == "127.0.0.1"
    assert args.port == 8000
    assert args.db is None
    assert args.seed_demo is False
    assert args.today is None


def test_build_parser_options():
    args = cli.build_parser().parse_args(
        ["--host", "0.0.0.0", "--port", "8137", "--db", "/tmp/x.db", "--seed-demo", "--today", "2026-12-18"]
    )
    assert args.host == "0.0.0.0"
    assert args.port == 8137
    assert args.db == "/tmp/x.db"
    assert args.seed_demo is True
    assert args.today == "2026-12-18"


def test_run_seed_creates_db_and_is_idempotent(tmp_path):
    db_path = str(tmp_path / "cli.db")
    first = cli.run_seed(db_path, "2026-12-18")
    assert first["created"] is True
    assert first["path_id"] == 1
    second = cli.run_seed(db_path, "2026-12-18")
    assert second["created"] is False
    assert second["path_id"] == 1
    connection = db.connect(db_path)
    try:
        assert connection.execute("SELECT COUNT(*) FROM paths").fetchone()[0] == 1
    finally:
        connection.close()


def test_run_seed_rejects_bad_today(tmp_path):
    with pytest.raises(ValueError):
        cli.run_seed(str(tmp_path / "bad.db"), "not-a-date")


def test_main_seed_and_no_uvicorn(tmp_path, monkeypatch, capsys):
    db_path = str(tmp_path / "main.db")
    called = {}

    def fake_run(app, host, port, log_level):
        called["app"] = app
        called["host"] = host
        called["port"] = port

    monkeypatch.setattr(cli.uvicorn, "run", fake_run)
    cli.main(["--db", db_path, "--port", "9999", "--seed-demo", "--today", "2026-12-18"])
    output = capsys.readouterr().out
    assert "Demo seeded" in output
    assert called["host"] == "127.0.0.1"
    assert called["port"] == 9999
    assert called["app"].state.db_path == db_path
    # Second run reports already present.
    cli.main(["--db", db_path, "--seed-demo", "--today", "2026-12-18"])
    assert "Demo already present" in capsys.readouterr().out
