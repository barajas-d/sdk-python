"""Offline transport checks for Point refund intents."""
import json

import pytest

import mercadopago
from mercadopago.config import RequestOptions
from mercadopago.http import HttpClient


class FakeHttpClient(HttpClient):
    """Record Point requests and return the HTTP response envelope unchanged."""

    def __init__(self):
        self.calls = []
        self.responses = {
            "post": {"status": 200, "response": {"id": "refund-123", "status": "created"}},
            "delete": {"status": 200, "response": None},
            "get": {"status": 200, "response": {
                "id": "refund-123", "status": "pending", "payment_id": 456, "amount": 12.5,
            }},
        }

    def post(self, url, headers, data=None, params=None, timeout=None, maxretries=None):
        self.calls.append(("post", url, headers, data, params, timeout, maxretries))
        return self.responses["post"]

    def delete(self, url, headers, params=None, timeout=None, maxretries=None):
        self.calls.append(("delete", url, headers, None, params, timeout, maxretries))
        return self.responses["delete"]

    def get(self, url, headers, params=None, timeout=None, maxretries=None):
        self.calls.append(("get", url, headers, None, params, timeout, maxretries))
        return self.responses["get"]


@pytest.fixture
def point_and_transport():
    """Build the public SDK facade with an in-memory transport, not credentials."""
    transport = FakeHttpClient()
    sdk = mercadopago.SDK("offline-token", http_client=transport)
    return sdk.point(), transport


def test_create_refund_intent_omits_optional_amount(point_and_transport):
    point, transport = point_and_transport

    result = point.create_refund_intent("device-123", 456)

    assert result is transport.responses["post"]
    method, url, headers, data, params, timeout, retries = transport.calls.pop()
    assert method == "post"
    assert url == "https://api.mercadopago.com/point/integration-api/devices/device-123/refund"
    assert json.loads(data) == {"payment_id": 456}
    assert params is None
    assert headers["Authorization"] == "Bearer offline-token"
    assert headers["Content-type"] == "application/json"
    assert timeout == 60.0
    assert retries == 3
    assert not transport.calls


@pytest.mark.parametrize("amount", [12.5, 0])
def test_create_refund_intent_includes_amount_and_custom_headers(point_and_transport, amount):
    point, transport = point_and_transport
    options = RequestOptions(custom_headers={"X-Test-Refund": "partial"},
                             connection_timeout=8.0, max_retries=1)

    result = point.create_refund_intent("device-123", 456, amount=amount,
                                        request_options=options)

    assert result is transport.responses["post"]
    method, url, headers, data, params, timeout, retries = transport.calls.pop()
    assert method == "post"
    assert url == "https://api.mercadopago.com/point/integration-api/devices/device-123/refund"
    assert json.loads(data) == {"payment_id": 456, "amount": amount}
    assert params is None
    assert headers["Authorization"] == "Bearer offline-token"
    assert headers["X-Test-Refund"] == "partial"
    assert headers["Content-type"] == "application/json"
    assert timeout == 8.0
    assert retries == 1
    assert not transport.calls


def test_cancel_refund_intent_uses_device_scoped_delete(point_and_transport):
    point, transport = point_and_transport
    options = RequestOptions(custom_headers={"X-Test-Refund": "cancel"})

    result = point.cancel_refund_intent("device-123", "refund-123",
                                        request_options=options)

    assert result is transport.responses["delete"]
    method, url, headers, data, params, _, _ = transport.calls.pop()
    assert method == "delete"
    assert url == ("https://api.mercadopago.com/point/integration-api/devices/"
                   "device-123/refund/refund-123")
    assert data is None
    assert params is None
    assert headers["Authorization"] == "Bearer offline-token"
    assert headers["X-Test-Refund"] == "cancel"
    assert not transport.calls


def test_get_refund_intent_uses_global_refund_uri(point_and_transport):
    point, transport = point_and_transport
    options = RequestOptions(custom_headers={"X-Test-Refund": "status"})

    result = point.get_refund_intent("refund-123", request_options=options)

    assert result is transport.responses["get"]
    method, url, headers, data, params, _, _ = transport.calls.pop()
    assert method == "get"
    assert url == "https://api.mercadopago.com/point/integration-api/refund/refund-123"
    assert data is None
    assert params is None
    assert headers["Authorization"] == "Bearer offline-token"
    assert headers["Content-type"] == "application/json"
    assert headers["X-Test-Refund"] == "status"
    assert not transport.calls
