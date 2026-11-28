"""Executable entry point for the Bookstore Desktop packaged backend."""
import argparse
import os
import uvicorn
import sys
from pathlib import Path
from alembic.config import Config
from alembic import command


def main():
    parser = argparse.ArgumentParser(description="Bookstore Desktop API service")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--database", default="")
    args = parser.parse_args()
    if args.database:
        normalized = args.database.replace("\\", "/")
        os.environ["DATABASE_URL"] = f"sqlite:///{normalized}"
    os.environ.setdefault("APP_ENV", "desktop")
    os.environ.setdefault("APP_DEBUG", "false")
    os.environ.setdefault("DEMO_MODE", "false")
    base_dir = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    migration_cfg = base_dir / "alembic.ini"
    if migration_cfg.exists():
        alembic_cfg = Config(str(migration_cfg))
        alembic_cfg.set_main_option("script_location", str(base_dir / "migrations"))
        alembic_cfg.set_main_option("sqlalchemy.url", os.environ.get("DATABASE_URL", "sqlite:///./data/bookstore.db"))
        command.upgrade(alembic_cfg, "head")
    uvicorn.run("app.main:app", host=args.host, port=args.port, log_level="info")


if __name__ == "__main__":
    main()
