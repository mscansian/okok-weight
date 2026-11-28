import logging
from collections.abc import Iterator

import pytest
import sentry_sdk
from sentry_sdk.envelope import Envelope
from sentry_sdk.transport import Transport

from scale_server import monitoring
from scale_server.config import Settings
from scale_server.monitoring import sample_trace


def test_given_a_health_check_when_sampled_then_it_is_not_traced() -> None:
    assert sample_trace({"asgi_scope": {"type": "http", "path": "/api/v1/health"}}) == 0.0


def test_given_any_other_request_when_sampled_then_it_is_traced() -> None:
    assert sample_trace({"asgi_scope": {"type": "http", "path": "/mcp"}}) == 1.0


class Captured(Transport):
    """Keeps what the SDK would have sent, instead of sending it."""

    def __init__(self) -> None:
        super().__init__()
        self.envelopes: list[Envelope] = []

    def capture_envelope(self, envelope: Envelope) -> None:
        self.envelopes.append(envelope)

    def releases(self) -> list[object]:
        """The release on every event, span and log that went out."""
        found: list[object] = []
        for envelope in self.envelopes:
            for item in envelope.items:
                payload = item.payload.json or {}
                if item.type in ("event", "transaction"):
                    found.append(payload.get("release"))
                for entry in payload.get("items", []):
                    found.append(entry.get("attributes", {}).get("sentry.release", {}).get("value"))
        return found


@pytest.fixture
def sent() -> Iterator[Captured]:
    """Starts nothing itself. A test starts monitoring, then sends through
    this. Sentry's client is global, so it is stopped again afterwards."""
    captured = Captured()
    yield captured
    sentry_sdk.init()


def send_one_of_each(transport: Captured) -> None:
    client = sentry_sdk.get_client()
    client.transport = transport
    sentry_sdk.capture_message("an issue")
    logging.getLogger("tests").warning("a log line")
    with sentry_sdk.start_span(name="a request"):
        pass
    client.flush()


def test_given_no_release_when_monitoring_starts_in_a_git_checkout_then_nothing_names_one(
    settings: Settings, sent: Captured
) -> None:
    """The SDK would take HEAD for the release, and HEAD does not hold a
    checkout's uncommitted changes."""
    monitoring.start(settings.model_copy(update={"sentry_dsn": "https://key@sentry.example/1"}))

    send_one_of_each(sent)

    assert len(sent.releases()) >= 3
    assert set(sent.releases()) == {None}


def test_given_a_release_when_monitoring_starts_then_everything_names_it(settings: Settings, sent: Captured) -> None:
    monitoring.start(settings.model_copy(update={"sentry_dsn": "https://key@sentry.example/1", "release": "abc123"}))

    send_one_of_each(sent)

    assert len(sent.releases()) >= 3
    assert set(sent.releases()) == {"abc123"}


def test_given_a_shell_with_a_sentry_dsn_when_a_test_builds_settings_then_monitoring_stays_off(
    settings: Settings,
) -> None:
    assert settings.sentry_dsn is None
    assert settings.sentry_browser_dsn is None
