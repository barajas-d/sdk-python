"""Offline contract tests for Point terminal actions and terminal inventory."""

import json

import pytest

from mercadopago.config import RequestOptions
from mercadopago.core import MPBase
from mercadopago.http import HttpClient
from mercadopago.resources.point import Point


class RecordingHttpClient(HttpClient):
    """Record transport arguments and return a normalized, parsed JSON response."""

    def __init__(self):
        self.calls = []

    def get(self, url, headers, params=None, timeout=None, maxretries=None):
        self.calls.append(("GET", url, headers, params, timeout, maxretries))
        if url.endswith("/terminals/v1/list"):
            return {"status": 200, "response": {"terminals": [{"id": "DEVICE-1"}]}}
        return {"status": 200, "response": {"id": "ACTION-1", "status": "sent"}}

    def post(self, url, headers, data=None, params=None, timeout=None, maxretries=None):
        self.calls.append(("POST", url, headers, data, params, timeout, maxretries))
        if url.endswith("/cancel"):
            return {"status": 200, "response": None}
        return {"status": 200, "response": {"id": "ACTION-1", "status": "pending"}}


@pytest.fixture
def terminal_and_transport():
    """Use a transport that cannot connect to a real payment API."""
    from mercadopago import SDK
    from mercadopago.resources import Terminal

    transport = RecordingHttpClient()
    sdk = SDK("OFFLINE_TOKEN", http_client=transport)
    terminal = sdk.terminal()
    assert isinstance(terminal, Terminal)
    assert isinstance(terminal, MPBase)
    assert issubclass(Point, MPBase)
    return terminal, transport


def test_create_action_sends_exact_json_body_and_returns_response(terminal_and_transport):
    terminal, transport = terminal_and_transport
    action = {
        "type": "PRINT_INFO",
        "external_reference": "job-123",
        "config": {"device_id": "DEVICE-1"},
        "content": {"source": "https://example.org/receipt.png"},
    }
    options = RequestOptions(custom_headers={"x-idempotency-key": "offline-job"})

    result = terminal.create_action(action, request_options=options)

    assert result == {"status": 200, "response": {"id": "ACTION-1", "status": "pending"}}
    assert len(transport.calls) == 1
    method, url, headers, data, params, timeout, maxretries = transport.calls[0]
    assert method == "POST"
    assert url == "https://api.mercadopago.com/terminals/v1/actions"
    assert json.loads(data) == action
    assert params is None
    assert headers["Authorization"] == "Bearer OFFLINE_TOKEN"
    assert headers["Content-type"] == "application/json"
    assert headers["x-idempotency-key"] == "offline-job"
    assert timeout == options.connection_timeout
    assert maxretries == options.max_retries


def test_get_action_uses_get_with_action_id_and_no_payload(terminal_and_transport):
    terminal, transport = terminal_and_transport

    result = terminal.get_action("ACTION-1")

    assert result == {"status": 200, "response": {"id": "ACTION-1", "status": "sent"}}
    assert len(transport.calls) == 1
    method, url, headers, params, _, _ = transport.calls[0]
    assert method == "GET"
    assert url == "https://api.mercadopago.com/terminals/v1/actions/ACTION-1"
    assert params is None
    assert headers["Authorization"] == "Bearer OFFLINE_TOKEN"


def test_cancel_action_posts_without_a_body(terminal_and_transport):
    terminal, transport = terminal_and_transport

    result = terminal.cancel_action("ACTION-1")

    assert result == {"status": 200, "response": None}
    assert len(transport.calls) == 1
    method, url, headers, data, params, _, _ = transport.calls[0]
    assert method == "POST"
    assert url == "https://api.mercadopago.com/terminals/v1/actions/ACTION-1/cancel"
    assert data is None
    assert params is None
    assert headers["Authorization"] == "Bearer OFFLINE_TOKEN"


def test_list_all_gets_terminals_and_returns_json(terminal_and_transport):
    terminal, transport = terminal_and_transport

    result = terminal.list_all()

    assert result == {"status": 200, "response": {"terminals": [{"id": "DEVICE-1"}]}}
    assert len(transport.calls) == 1
    method, url, headers, params, _, _ = transport.calls[0]
    assert method == "GET"
    assert url == "https://api.mercadopago.com/terminals/v1/list"
    assert params is None
    assert headers["Authorization"] == "Bearer OFFLINE_TOKEN"


def test_update_operation_mode_patches_setup_with_unchanged_json_body(
    terminal_and_transport, monkeypatch
):
    terminal, transport = terminal_and_transport
    payload = {"terminals": [
        {"id": "DEVICE-1", "operating_mode": "PDV"},
        {"id": "DEVICE-2", "operating_mode": "STANDALONE"},
    ]}
    original = json.loads(json.dumps(payload))
    options = RequestOptions(custom_headers={"x-request-id": "offline-setup"})
    expected = {"status": 200, "response": None}

    def fake_request(method, url, **kwargs):
        transport.calls.append((method, url, kwargs))
        return expected

    monkeypatch.setattr(transport, "request", fake_request)
    result = terminal.update_operation_mode(payload, request_options=options)

    assert result is expected
    assert payload == original
    assert len(transport.calls) == 1
    method, url, kwargs = transport.calls[0]
    assert method == "PATCH"
    assert url == "https://api.mercadopago.com/terminals/v1/setup"
    assert json.loads(kwargs["data"]) == original
    assert kwargs["headers"]["Authorization"] == "Bearer OFFLINE_TOKEN"
    assert kwargs["headers"]["Content-type"] == "application/json"
    assert kwargs["headers"]["x-request-id"] == "offline-setup"
    assert kwargs["timeout"] == options.connection_timeout
    assert kwargs["maxretries"] == options.max_retries
