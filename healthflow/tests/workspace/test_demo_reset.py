"""The nightly Demo reset removes what visitors created (HF-1, ADR 0008)."""
import io

import pytest
from sqlalchemy import func, select

from healthflow.auth.security import verify_password
from healthflow.database.models import (
    Base, Broker, Client, Document, PhiAccessLog, RefreshToken, Task,
)
from healthflow.workspace.demo_documents import DEMO_EMAIL, DEMO_FIXTURE_MARKERS, seed_demo_documents
from healthflow.workspace.demo_reset import AUDIT_TABLES, broker_owned_tables, reset_demo_data
from healthflow.workspace.document_storage import FakeDocumentStorage

DEMO_PASSWORD = "Published-demo-password-1!"


async def _demo_with_visitor_data(db, store):
    demo = Broker(email=DEMO_EMAIL, full_name="Visitor renamed me", hashed_password="changed-by-a-visitor",
                  is_active=False, failed_login_count=4)
    visitor = Broker(email="visitor@example.test", full_name="A Visitor", hashed_password="unused", is_active=True)
    admin = Broker(email="operator@example.test", full_name="Operator", hashed_password="unused",
                   role="admin", is_active=True)
    db.add_all([demo, visitor, admin])
    await db.flush()
    db.add_all([
        Client(broker_id=demo.id, full_name="Eleanor Rigby", zip_code="10001", age=70, income_level="low"),
        Client(broker_id=visitor.id, full_name="Maybe a real person", zip_code="10002", age=64, income_level="high"),
        Task(broker_id=visitor.id, title="Call about the denial", notes="free text a visitor typed"),
        RefreshToken(broker_id=visitor.id),
        PhiAccessLog(broker_id=visitor.id, table_name="clients", operation="select", row_ids=[], row_count=0,
                     endpoint="GET /clients"),
    ])
    await db.flush()
    visitor_client = (await db.scalars(select(Client).where(Client.broker_id == visitor.id))).one()
    store.put("visitor-object", io.BytesIO(b"%PDF-1.4 visitor"), "application/pdf")
    db.add(Document(broker_id=visitor.id, client_id=visitor_client.id, display_filename="denial.pdf",
                    verified_type="pdf", byte_length=16, object_key="visitor-object"))
    await db.commit()
    await seed_demo_documents(db, store, demo.id, fixture_ids=list(DEMO_FIXTURE_MARKERS))
    return demo, visitor, admin


async def _count(db, model):
    return await db.scalar(select(func.count()).select_from(model))


async def _reset(db, store):
    return await reset_demo_data(db, store, demo_password=DEMO_PASSWORD, demo_full_name="Dr. Sarah Vance")


@pytest.mark.anyio
async def test_the_reset_removes_visitors_and_everything_entered(db_session, monkeypatch):
    monkeypatch.setenv("SEED_DEMO", "1")
    store = FakeDocumentStorage()
    demo, visitor, admin = await _demo_with_visitor_data(db_session, store)
    assert store._objects  # the visitor's object and the Demo Documents

    report = await _reset(db_session, store)

    emails = set((await db_session.scalars(select(Broker.email))).all())
    assert emails == {DEMO_EMAIL, admin.email}
    for model in (Client, Task, Document, RefreshToken):
        assert await _count(db_session, model) == 0, model.__tablename__
    assert store._objects == {}
    assert report.brokers_removed == 1
    assert report.objects_removed == 1 + len(DEMO_FIXTURE_MARKERS)


@pytest.mark.anyio
async def test_the_demo_broker_gets_its_published_sign_in_back(db_session, monkeypatch):
    monkeypatch.setenv("SEED_DEMO", "1")
    store = FakeDocumentStorage()
    demo, _, _ = await _demo_with_visitor_data(db_session, store)

    await _reset(db_session, store)

    restored = (await db_session.scalars(select(Broker).where(Broker.email == DEMO_EMAIL))).one()
    await db_session.refresh(restored)
    assert restored.id == demo.id
    assert verify_password(DEMO_PASSWORD, restored.hashed_password)
    assert (restored.full_name, restored.role, restored.is_active, restored.failed_login_count) == (
        "Dr. Sarah Vance", "broker", True, 0)


@pytest.mark.anyio
async def test_the_audit_trail_is_kept(db_session, monkeypatch):
    monkeypatch.setenv("SEED_DEMO", "1")
    store = FakeDocumentStorage()
    await _demo_with_visitor_data(db_session, store)
    before = await _count(db_session, PhiAccessLog)

    await _reset(db_session, store)

    assert await _count(db_session, PhiAccessLog) >= before > 0


@pytest.mark.anyio
async def test_running_the_reset_twice_is_safe(db_session, monkeypatch):
    monkeypatch.setenv("SEED_DEMO", "1")
    store = FakeDocumentStorage()
    await _demo_with_visitor_data(db_session, store)

    await _reset(db_session, store)
    second = await _reset(db_session, store)

    assert second.brokers_removed == 0
    assert second.objects_removed == 0
    assert set((await db_session.scalars(select(Broker.email))).all()) == {DEMO_EMAIL, "operator@example.test"}


@pytest.mark.anyio
async def test_a_failed_object_removal_leaves_rows_naming_the_object_for_the_next_run(db_session, monkeypatch):
    monkeypatch.setenv("SEED_DEMO", "1")
    store = FakeDocumentStorage()
    await _demo_with_visitor_data(db_session, store)

    def unavailable(key):
        raise ConnectionError("document store unavailable")

    monkeypatch.setattr(store, "remove", unavailable)
    with pytest.raises(ConnectionError):
        await _reset(db_session, store)
    await db_session.rollback()

    assert await _count(db_session, Document) == 1 + len(DEMO_FIXTURE_MARKERS)
    monkeypatch.undo()
    monkeypatch.setenv("SEED_DEMO", "1")
    await _reset(db_session, store)
    assert store._objects == {}


@pytest.mark.anyio
@pytest.mark.parametrize("value", [None, "0"])
async def test_the_reset_refuses_outside_the_demo(db_session, monkeypatch, value):
    if value is None:
        monkeypatch.delenv("SEED_DEMO", raising=False)
    else:
        monkeypatch.setenv("SEED_DEMO", value)
    db_session.add(Broker(email="partner@example.test", full_name="Design Partner", hashed_password="unused"))
    await db_session.commit()

    with pytest.raises(PermissionError):
        await _reset(db_session, FakeDocumentStorage())

    assert await _count(db_session, Broker) == 1


def test_every_broker_owned_table_is_either_emptied_or_audit_trail():
    with_broker = {table.name for table in Base.metadata.sorted_tables if "broker_id" in table.c}
    emptied = {table.name for table in broker_owned_tables()}
    assert emptied | AUDIT_TABLES == with_broker
    assert not emptied & AUDIT_TABLES


def test_kept_audit_tables_hold_identifiers_and_actions_only():
    # A column added to an audit table could start holding what a visitor typed,
    # which the nightly reset would then keep. Review it here before adding it.
    columns = {name: {column.name for column in Base.metadata.tables[name].c} for name in AUDIT_TABLES}
    assert columns == {
        "phi_access_log": {"id", "broker_id", "table_name", "operation", "row_ids", "row_count", "endpoint",
                           "created_at"},
        "document_events": {"id", "broker_id", "document_id", "client_id", "actor_id", "actor_kind", "action",
                            "outcome", "occurred_at"},
    }
