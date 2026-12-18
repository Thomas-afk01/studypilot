"""Command line entry point: studypilot [--host] [--port] [--db] [--seed-demo]."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

import uvicorn

from . import config, db, seed
from .api import create_app


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="studypilot",
        description="StudyPilot: plan-first AI study companion",
    )
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="Bind port (default 8000)")
    parser.add_argument(
        "--db",
        default=None,
        help="SQLite database path (default: STUDY_PILOT_DB or ./studypilot.db)",
    )
    parser.add_argument(
        "--seed-demo",
        action="store_true",
        help="Seed the sample demo path and sources if not already present",
    )
    parser.add_argument(
        "--today",
        default=None,
        help="ISO date (YYYY-MM-DD) used for deterministic demo seeding",
    )
    return parser


def run_seed(db_path: str, today: str | None = None) -> dict:
    db.init_db(db_path)
    conn = db.connect(db_path)
    try:
        return seed.seed_demo(conn, today=today)
    finally:
        conn.close()


def main(argv: Sequence[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    db_path = config.resolve_db_path(args.db)
    if args.seed_demo:
        try:
            result = run_seed(db_path, args.today)
        except (FileNotFoundError, ValueError) as exc:
            print(f"Seed failed: {exc}", file=sys.stderr)
            raise SystemExit(1) from exc
        if result["created"]:
            print(
                f"Demo seeded: {result['title']} (path {result['path_id']}, "
                f"{result.get('lessons', 0)} lessons) in {db_path}"
            )
        else:
            print(f"Demo already present: {result['title']} (path {result['path_id']})")
    app = create_app(db_path)
    uvicorn.run(app, host=args.host, port=args.port, log_level="info")


if __name__ == "__main__":
    main()
