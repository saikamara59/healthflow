"""Nightly reset of the public Demo to its seeded state (HF-1).

Runs on the Demo machine, next to the app it reseeds:

    fly ssh console --app healthflow-demo -C "python -m scripts.reset_demo"

.github/workflows/demo-reset.yml runs it every night. It removes every visitor
account and everything created in the Demo (healthflow/workspace/demo_reset.py),
then runs seed.py, which restores the demo Broker's Clients and Demo Documents
through the running app.

Agent sessions held in the running API process's memory are not reachable
from here; the workflow restarts the app afterwards to clear them. When running
this by hand, restart the app too: flyctl apps restart healthflow-demo

Exits non-zero on any failure, so the scheduled workflow fails and GitHub
notifies the repository owner. Safe to run again after a failure.
"""
import asyncio
import subprocess
import sys
from pathlib import Path

from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parent.parent


async def _reset():
    from healthflow.database.config import async_session_factory
    from healthflow.workspace.demo_reset import reset_demo_data
    from healthflow.workspace.document_storage import storage_from_environment
    from seed import BROKER

    async with async_session_factory() as session:
        return await reset_demo_data(
            session, storage_from_environment(),
            demo_password=BROKER["password"], demo_full_name=BROKER["full_name"],
        )


def main() -> int:
    load_dotenv()
    from healthflow.environment import is_demo

    if not is_demo():
        print("Refusing: the Demo reset runs only where SEED_DEMO=1.", file=sys.stderr)
        return 2
    sys.path.insert(0, str(REPO_ROOT))
    try:
        report = asyncio.run(_reset())
    except Exception as exc:
        # Type only: provider errors can carry credentials or object keys.
        print(f"Demo reset FAILED while removing data ({type(exc).__name__}). Run it again; "
              "it is safe to repeat.", file=sys.stderr)
        return 1
    print(f"Removed {report.brokers_removed} visitor accounts, {report.objects_removed} stored Documents, "
          f"and rows from {len(report.rows_removed)} tables.")
    for table, count in sorted(report.rows_removed.items()):
        print(f"  {table}: {count}")

    sys.stdout.flush()
    seeded = subprocess.run([sys.executable, "seed.py"], cwd=REPO_ROOT)
    if seeded.returncode != 0:
        print("Demo reset FAILED while reseeding: the Demo may have no Clients until it is run "
              "again.", file=sys.stderr)
        return 1
    print("Demo reset complete: seeded state restored.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
