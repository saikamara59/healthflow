"""Per-environment settings that change what the product offers (Demo, Staging, Production).

Read on every call, not at import, so a test can change one with monkeypatch
and an operator's change takes effect on the next request after a restart.
"""
import os

_OFF = {"0", "false", "no", "off"}


def is_demo() -> bool:
    """The public Demo, which holds invented information only (ADR 0008).

    `SEED_DEMO=1` already marks the Demo: it seeds the demo Broker, forbids
    Document uploads, and gates the Demo Document fixtures. Staging and
    Production never set it.
    """
    return os.getenv("SEED_DEMO") == "1"


def free_text_agents_enabled() -> bool:
    """Whether Draft Appeal, Explain Coverage, and Ask HealthFlow may run (ADR 0004).

    These agents read free text or Documents. If the Anthropic BAA is not signed
    in time, Production launches with `FREE_TEXT_AGENTS_ENABLED=false` and only
    the structured Tools running. On by default, so the Demo and Staging keep
    working as before.
    """
    return os.getenv("FREE_TEXT_AGENTS_ENABLED", "true").strip().lower() not in _OFF
