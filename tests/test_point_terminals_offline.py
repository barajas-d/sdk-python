"""Offline wire-level checks for Point terminal actions and terminal listing."""
import json

import pytest

from mercadopago import SDK
from mercadopago.config import RequestOptions
from mercadopago.http import HttpClient
from mercadopago.resources.point import Point


class RecordingHttpClient(HttpClient):
    """Record requests and return a caller-selected response without I/O."""

    def __init__(self):
        self.calls = []
        self.result = {"status": 200, "response": None}

    def get(self, url, headers, params=None, timeout=None, maxretries=None):
        self.calls.append(("GET", url, headers, params, timeout, maxretries))
        return self.result

    def post(self, url, headers, data=None, params=None, timeout=None, maxretries=None):
        self.calls.append(("POST", url, headers, data, params, timeout, maxretries))
        return self.result

    def delete(self, url, headers, params=None, timeout=None, maxretries=None):
        self.calls.append(("DELETE", url, headers, params, timeout, maxretries))
        return self.result


@pytest.fixture
def point_client():
    """Build the public SDK facade using a transport that cannot reach the API."""
    transport = RecordingHttpClient()
    sdk = SDK("offline-test-token", http_client=transport)
    point = sdk.point()
    assert isinstance(point, Point)
    return point, transport


@pytest.mark.parametrize(
    "payload",
    [
        {
            "type": "PRINT_INFO",
            "external_reference": "receipt-1",
            "config": {"device_id": "terminal-1"},
            "content": {"source": "https://example.org/receipt.png"},
        },
        {
            "type": "PRINT_DTE",
            "external_reference": "tax-1",
            "config": {"device_id": "terminal-2"},
            "content": {"dte_data": "PHhtbD4="},
        },
    ],
)
def test_create_terminal_action_sends_json_and_returns_envelope(point_client, payload):
    point, transport = point_client
    expected = {"status": 200, "response": {"id": "action-1", "status": "pending"}}
    transport.result = expected

    assert point.create_terminal_action(payload) is expected
    assert len(transport.calls) == 1
    method, url, headers, data, params, timeout, maxretries = transport.calls[0]
    assert method == "POST"
    assert url == point.config.api_base_url + "/terminals/v1/actions"
    assert json.loads(data) == payload
    assert params is None
    assert headers["Authorization"] == "Bearer offline-test-token"
    assert headers["Content-type"] == point.config.mime_json
    assert timeout == point.request_options.connection_timeout
    assert maxretries == point.request_options.max_retries


def test_create_terminal_action_rejects_non_dict_without_transport(point_client):
    point, transport = point_client
    with pytest.raises(ValueError, match="action_object must be a Dictionary"):
        point.create_terminal_action("not a JSON object")
    assert transport.calls == []


@pytest.mark.parametrize(
    ("operation", "method", "path", "response"),
    [
        (
            lambda point: point.get_terminal_action(123),
            "GET",
            "/terminals/v1/actions/123",
            {"status": 200, "response": {"id": "123", "status": "printed"}},
        ),
        (
            lambda point: point.cancel_terminal_action(123),
            "POST",
            "/terminals/v1/actions/123/cancel",
            {"status": 200, "response": None},
        ),
        (
            lambda point: point.list_terminals(),
            "GET",
            "/terminals/v1/list",
            {"status": 200, "response": {"terminals": [{"id": "terminal-1"}]}},
        ),
    ],
)
def test_terminal_operations_use_expected_wire_request(
    point_client, operation, method, path, response
):
    point, transport = point_client
    transport.result = response

    assert operation(point) is response
    assert len(transport.calls) == 1
    call = transport.calls[0]
    assert call[0] == method
    assert call[1] == point.config.api_base_url + path
    assert call[2]["Authorization"] == "Bearer offline-test-token"
    assert call[2]["Content-type"] == point.config.mime_json
    if method == "POST":
        assert call[3:] == (
            None,
            None,
            point.request_options.connection_timeout,
            point.request_options.max_retries,
        )
    else:
        assert call[3:] == (
            None,
            point.request_options.connection_timeout,
            point.request_options.max_retries,
        )


def test_terminal_operations_forward_per_call_request_options(point_client):
    point, transport = point_client
    options = RequestOptions()
    options.access_token = "override-token"
    options.connection_timeout = 7
    options.max_retries = 2
    payload = {
        "type": "PRINT_INFO",
        "external_reference": "receipt-2",
        "config": {"device_id": "terminal-3"},
        "content": {"source": "https://example.org/another.png"},
    }

    point.create_terminal_action(payload, request_options=options)
    point.get_terminal_action("action-1", request_options=options)
    point.cancel_terminal_action("action-1", request_options=options)
    point.list_terminals(request_options=options)

    assert len(transport.calls) == 4
    for call in transport.calls:
        assert call[2]["Authorization"] == "Bearer override-token"
        assert call[-2:] == (7, 2)
    assert transport.calls[0][3] is not None
    assert json.loads(transport.calls[0][3]) == payload
    assert transport.calls[1][3] is None
    assert transport.calls[2][3:5] == (None, None)
    assert transport.calls[3][3] is None
