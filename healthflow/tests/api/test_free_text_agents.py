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
