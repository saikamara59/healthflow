"""Return the public Demo to its seeded state (HF-1, ADR 0008).

The Demo is public, accepts free text, and sits outside every BAA, so a visitor
may enter real details despite the notice. Every night this removes what
visitors created, from the database and the document store, before `seed.py`
restores the demo Broker, its Clients, and the Demo Documents.

What is removed is derived from the schema, not a hand-kept list: every row of
every table with a `broker_id` column, so a Broker-owned table added later is
covered without anyone remembering this file. Then every Broker account except
the demo Broker and operator admins. The demo Broker keeps its id but gets its
published password and name back, because visitors share it.

Kept:
- Operator admin accounts (created out-of-band, never by a visitor).
- The audit trail, which holds identifiers and actions only (`AUDIT_TABLES`).
- Global tables without a `broker_id` (prompt variants, forensics access log).

Running it twice is the same as running it once: removing a missing object is a
no-op in every storage adapter, and the second run finds only seeded rows.
"""
from dataclasses import dataclass, field

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from healthflow.auth.security import hash_password
from healthflow.auth.tenant_context import system_context
from healthflow.database.models import Base, Broker, DemoDocumentCleanupIntent, Document
from healthflow.environment import is_demo
from healthflow.workspace.demo_documents import DEMO_EMAIL
from healthflow.workspace.document_storage import DocumentStorage

# Identifiers and actions only, never what a Broker typed, so they are kept as
# the trail of who did what (as Offboarding keeps it, ADR 0010).
# agent_invocation_log is not here: its details and error text can hold input.
AUDIT_TABLES = frozenset({"phi_access_log", "document_events"})


@dataclass
class DemoResetReport:
    objects_removed: int = 0
    rows_removed: dict[str, int] = field(default_factory=dict)
    brokers_removed: int = 0


def broker_owned_tables():
    """Tables the reset empties, children before parents so foreign keys hold."""
    return [
        table for table in reversed(Base.metadata.sorted_tables)
        if "broker_id" in table.c and table.name not in AUDIT_TABLES
    ]


async def reset_demo_data(
    session: AsyncSession,
    storage: DocumentStorage | None,
    *,
    demo_password: str,
    demo_full_name: str,
) -> DemoResetReport:
    """Remove everything visitors created. The caller reseeds afterwards.

    Refuses outside the Demo, so it can never run against Staging or Production.
    Document objects are removed before their rows: if this fails part way, the
    rows still name the objects and the next run removes them.
    """
    if not is_demo():
        raise PermissionError("The Demo reset runs only where SEED_DEMO=1")
    report = DemoResetReport()
    with system_context("nightly Demo reset to seeded state"):
        keys = set((await session.scalars(select(Document.object_key))).all())
        keys.update((await session.scalars(select(DemoDocumentCleanupIntent.object_key))).all())
        if keys and storage is None:
            raise RuntimeError("Demo Documents exist but no document store is configured")
        for key in sorted(keys):
            storage.remove(key)
        report.objects_removed = len(keys)

        for table in broker_owned_tables():
            count = await session.scalar(select(func.count()).select_from(table))
            if count:
                await session.execute(delete(table))
                report.rows_removed[table.name] = count

        visitors = await session.execute(
            delete(Broker).where(Broker.email != DEMO_EMAIL, Broker.role != "admin")
        )
        report.brokers_removed = visitors.rowcount or 0
        await session.execute(
            update(Broker).where(Broker.email == DEMO_EMAIL).values(
                hashed_password=hash_password(demo_password),
                full_name=demo_full_name,
                role="broker",
                is_active=True,
                failed_login_count=0,
                locked_until=None,
            )
        )
        await session.commit()
    return report
