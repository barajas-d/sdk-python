"""Offline tests for the terminal operation-mode endpoint."""
import json

import mercadopago
from mercadopago.config import RequestOptions
from mercadopago.core import MPBase
from mercadopago.http import HttpClient
from mercadopago.resources import Terminal


class RecordingHttpClient(HttpClient):
    """Record the HTTP verb and arguments without creating a network session."""

    def __init__(self):
        self.calls = []
        self.result = {"status": 200, "response": None}

    def request(self, method, url, maxretries=None, **kwargs):
        self.calls.append((method, url, maxretries, kwargs))
        return self.result


def test_terminal_mode_patch_sends_required_json_and_preserves_envelope():
    transport = RecordingHttpClient()
    sdk = mercadopago.SDK("offline-token", http_client=transport)
    terminal = sdk.terminal()
    assert isinstance(terminal, Terminal)
    assert isinstance(terminal, MPBase)
    assert terminal.request_options is sdk.request_options

    terminals = [
        {"id": "device-1", "operating_mode": "PDV"},
        {"id": "device-2", "operating_mode": "STANDALONE"},
    ]
    result = terminal.update_operation_mode(terminals)

    assert result is transport.result
    assert len(transport.calls) == 1
    method, url, retries, args = transport.calls[0]
    assert method == "PATCH"
    assert url == "https://api.mercadopago.com/terminals/v1/setup"
    assert json.loads(args["data"]) == {"terminals": terminals}
    assert args["params"] is None
    assert args["headers"]["Authorization"] == "Bearer offline-token"
    assert args["headers"]["Content-type"] == "application/json"
    assert args["timeout"] == sdk.request_options.connection_timeout
    assert retries == sdk.request_options.max_retries


def test_terminal_mode_accepts_per_call_request_options():
    transport = RecordingHttpClient()
    sdk = mercadopago.SDK("offline-token", http_client=transport)
    resource_options = RequestOptions(
        access_token="resource-token",
        connection_timeout=5.0,
        max_retries=1,
    )
    call_options = RequestOptions(
        access_token="call-token",
        connection_timeout=2.0,
        max_retries=0,
        custom_headers={"x-test-header": "offline"},
    )
    terminal = sdk.terminal(request_options=resource_options)
    assert isinstance(terminal, Terminal)
    assert terminal.request_options is resource_options

    response = terminal.update_operation_mode(
        [{"id": "device-3", "operating_mode": "PDV"}],
        request_options=call_options,
    )

    assert response is transport.result
    method, url, retries, args = transport.calls[0]
    assert method == "PATCH"
    assert url.endswith("/terminals/v1/setup")
    assert json.loads(args["data"]) == {
        "terminals": [{"id": "device-3", "operating_mode": "PDV"}]
    }
    assert args["headers"]["Authorization"] == "Bearer call-token"
    assert args["headers"]["x-test-header"] == "offline"
    assert args["timeout"] == 2.0
    assert retries == 0
