"""What this environment offers, for the frontend to adapt to.

Public because the sign-up page needs to know it is on the Demo before anyone
signs in. It returns two flags and nothing about any Broker or Client.
"""
from fastapi import APIRouter, HTTPException, status

from healthflow.environment import free_text_agents_enabled, is_demo

config_router = APIRouter(tags=["config"])

FREE_TEXT_AGENTS_OFF = (
    "Draft Appeal, Explain Coverage, Ask HealthFlow, and free-text deadline planning "
    "are switched off in this environment. Compare Plans, Estimate Costs, Check "
    "Network, and structured deadline planning still work."
)


@config_router.get("/config")
def environment_config() -> dict:
    return {
        "demo": is_demo(),
        "free_text_agents_enabled": free_text_agents_enabled(),
    }


def require_free_text_agents() -> None:
    """Refuse a request to an agent that reads free text when they are switched off."""
    if not free_text_agents_enabled():
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=FREE_TEXT_AGENTS_OFF)
