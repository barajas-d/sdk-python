"""Offline transport contract for Brazil transaction intents."""

import json

import pytest

from mercadopago import SDK
from mercadopago.config import RequestOptions
from mercadopago.core import MPBase
from mercadopago.http import HttpClient
from mercadopago.resources import TransactionIntent


class RecordingHttpClient(HttpClient):
    """Return opaque API responses and record requests without opening a session."""

    def __init__(self):
        self.calls = []

    def post(self, url, headers, data=None, params=None, timeout=None, maxretries=None):
        self.calls.append(("POST", url, headers, data, params, timeout, maxretries))
        return {"status": 201, "response": {"unmodeled": [1, 2]}}

    def get(self, url, headers, params=None, timeout=None, maxretries=None):
        self.calls.append(("GET", url, headers, None, params, timeout, maxretries))
        return {"status": 200, "response": {"unmodeled": "from API"}}


@pytest.fixture
def client():
    """Construct the public SDK with a dummy token and an offline transport."""
    transport = RecordingHttpClient()
    sdk = SDK("offline-token", http_client=transport)
    return sdk, transport


def test_process_passes_documented_json_body_and_preserves_response(client):
    """POST forwards the caller's body, without synthesizing response fields."""
    sdk, transport = client
    resource = sdk.transaction_intent()
    assert isinstance(resource, TransactionIntent)
    assert isinstance(resource, MPBase)
    assert resource.request_options is sdk.request_options

    body = {
        "external_reference": "PAYOUT-001",
        "point_of_interaction": {"type": "PIX"},
        "transaction": {"amount": 100.0, "currency_id": "BRL", "receiver": {}},
    }
    result = resource.process(body)

    method, url, headers, data, params, timeout, retries = transport.calls.pop()
    assert method == "POST"
    assert url == "https://api.mercadopago.com/v1/transaction-intents/process"
    assert json.loads(data) == body
    assert params is None
    assert headers["Authorization"] == "Bearer offline-token"
    assert headers["Content-type"] == "application/json"
    assert timeout == sdk.request_options.connection_timeout
    assert retries == sdk.request_options.max_retries
    assert result == {"status": 201, "response": {"unmodeled": [1, 2]}}


def test_get_uses_path_id_and_preserves_response(client):
    """GET uses an identifier in the path, not a query parameter."""
    sdk, transport = client
    result = sdk.transaction_intent().get("intent-123")

    method, url, headers, data, params, _, _ = transport.calls.pop()
    assert method == "GET"
    assert url == "https://api.mercadopago.com/v1/transaction-intents/intent-123"
    assert params is None
    assert data is None
    assert headers["Authorization"] == "Bearer offline-token"
    assert result == {"status": 200, "response": {"unmodeled": "from API"}}


@pytest.mark.parametrize("operation", ["process", "get"])
def test_call_options_override_resource_options(client, operation):
    """Per-call options reach MPBase, including custom headers and timeouts."""
    sdk, transport = client
    options = RequestOptions(
        connection_timeout=9,
        max_retries=2,
        custom_headers={"x-request-id": "offline-request"},
    )
    resource = sdk.transaction_intent()
    if operation == "process":
        resource.process({"transaction": {"amount": 1}}, request_options=options)
    else:
        resource.get(42, request_options=options)

    _, _, headers, _, _, timeout, retries = transport.calls.pop()
    assert headers["Authorization"] == "Bearer offline-token"
    assert headers["x-request-id"] == "offline-request"
    assert timeout == 9
    assert retries == 2


def test_factory_accepts_resource_options(client):
    """A factory override is used for requests without per-call options."""
    sdk, transport = client
    options = RequestOptions(custom_headers={"x-request-id": "factory-request"})
    resource = sdk.transaction_intent(request_options=options)
    assert resource.request_options is options
    resource.get("intent-123")
    assert transport.calls.pop()[2]["x-request-id"] == "factory-request"
