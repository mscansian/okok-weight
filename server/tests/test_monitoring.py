from collections.abc import Iterator

import pytest
import sentry_sdk

from scale_server import monitoring
from scale_server.config import Settings
from scale_server.monitoring import sample_trace


def test_given_a_health_check_when_sampled_then_it_is_not_traced() -> None:
    assert sample_trace({"asgi_scope": {"type": "http", "path": "/api/v1/health"}}) == 0.0


def test_given_any_other_request_when_sampled_then_it_is_traced() -> None:
    assert sample_trace({"asgi_scope": {"type": "http", "path": "/mcp"}}) == 1.0


@pytest.fixture
def monitoring_off() -> Iterator[None]:
    """Sentry's client is global, so a test that starts it stops it again."""
    yield
    sentry_sdk.init()


def test_given_no_release_when_monitoring_starts_in_a_git_checkout_then_none_is_reported(
    settings: Settings, monitoring_off: None
) -> None:
    """The SDK would take HEAD for the release, and HEAD does not hold a
    checkout's uncommitted changes."""
    monitoring.start(settings.model_copy(update={"sentry_dsn": "https://key@sentry.example/1"}))

    assert sentry_sdk.get_client().options["release"] is None


def test_given_a_release_when_monitoring_starts_then_it_is_reported(settings: Settings, monitoring_off: None) -> None:
    monitoring.start(settings.model_copy(update={"sentry_dsn": "https://key@sentry.example/1", "release": "abc123"}))

    assert sentry_sdk.get_client().options["release"] == "abc123"
    assert sentry_sdk.get_client().options["environment"] == "local"
