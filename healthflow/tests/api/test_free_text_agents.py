"""The agents that read free text can be switched off per environment (HF-2, ADR 0004).

If the Anthropic BAA is late, Production launches with FREE_TEXT_AGENTS_ENABLED
off: Draft Appeal and Explain Coverage refuse requests, the structured Tools keep
working, and /config tells the frontend so it can explain why.
"""
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from healthflow.api.config_router import FREE_TEXT_AGENTS_OFF
from healthflow.main import app

client = TestClient(app)
pytestmark = pytest.mark.usefixtures("signed_in")

TRANSLATE = ("/translate", {"document_text": "EMERGENCY CARE\nEmergency room: $90 copay", "question": "What is the ER copay?"})
APPEAL = ("/appeal", {"denial_text": "Claim denied. Reason code CO-50: not medically necessary."})
FREE_TEXT_ROUTES = [TRANSLATE, APPEAL]


@pytest.fixture
def agents_off(monkeypatch):
    monkeypatch.setenv("FREE_TEXT_AGENTS_ENABLED", "false")


@pytest.mark.parametrize("value", ["false", "0", "no", "off", " OFF "])
def test_every_off_spelling_switches_the_agents_off(monkeypatch, value):
    monkeypatch.setenv("FREE_TEXT_AGENTS_ENABLED", value)
    assert client.get("/config").json()["free_text_agents_enabled"] is False


def test_the_agents_are_on_by_default(monkeypatch):
    monkeypatch.delenv("FREE_TEXT_AGENTS_ENABLED", raising=False)
    assert client.get("/config").json()["free_text_agents_enabled"] is True


@pytest.mark.usefixtures("agents_off")
@pytest.mark.parametrize("path,body", FREE_TEXT_ROUTES)
def test_a_free_text_agent_refuses_when_switched_off(path, body):
    with patch("healthflow.api.routes.build_translation_agent") as translation, \
            patch("healthflow.api.routes.build_appeal_agent") as appeal:
        response = client.post(path, json=body)

    assert response.status_code == 503
    assert response.json()["detail"] == FREE_TEXT_AGENTS_OFF
    # The text never reached an agent.
    translation.assert_not_called()
    appeal.assert_not_called()


@pytest.mark.usefixtures("agents_off")
def test_the_structured_tools_still_work_when_free_text_agents_are_off():
    assert client.get("/plans/10001").status_code == 200
    response = client.post("/estimate", json={"plan_id": "H1234-001", "item_name": "Lisinopril", "item_type": "drug"})
    assert response.status_code != 503


def test_a_free_text_agent_runs_when_switched_on(monkeypatch):
    monkeypatch.setenv("FREE_TEXT_AGENTS_ENABLED", "true")
    with patch("healthflow.api.routes.build_translation_agent") as build:
        agent = MagicMock()
        agent.translate.return_value = ("The ER copay is $90.", ["EMERGENCY CARE"])
        build.return_value = agent
        path, body = TRANSLATE
        response = client.post(path, json=body)

    assert response.status_code == 200
    build.assert_called_once()


TEMPORAL_AGENT = "healthflow.agents.temporal_awareness.routes.TemporalAwarenessAgent"


@pytest.fixture
def broker_signed_in():
    """/temporal/plan asks for the Broker itself, beyond the app-wide requirement."""
    from healthflow.auth.dependencies import get_current_broker
    app.dependency_overrides[get_current_broker] = lambda: MagicMock()
    yield
    app.dependency_overrides.pop(get_current_broker, None)


@pytest.mark.usefixtures("agents_off", "broker_signed_in")
def test_free_text_deadline_planning_refuses_when_switched_off():
    with patch(TEMPORAL_AGENT) as build:
        response = client.post("/temporal/plan", json={"description": "My client lost their job last week."})

    assert response.status_code == 503
    assert response.json()["detail"] == FREE_TEXT_AGENTS_OFF
    # The description never reached the classifier.
    build.assert_not_called()


@pytest.mark.usefixtures("agents_off", "broker_signed_in")
def test_structured_deadline_planning_still_works_when_switched_off():
    with patch(TEMPORAL_AGENT) as build:
        build.return_value.generate_plan.return_value = {
            "event_type": "sep_job_loss", "trigger_date": "2026-12-01", "deadline": "2027-01-30",
            "days_remaining": 53, "urgency": "medium", "actions": [],
        }
        response = client.post(
            "/temporal/plan", json={"event": {"event_type": "sep_job_loss", "trigger_date": "2026-12-01"}},
        )

    assert response.status_code != 503
    build.assert_called_once()
