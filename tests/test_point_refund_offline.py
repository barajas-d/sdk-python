"""Offline transport tests for Point terminal refund intents."""

import json

import pytest

from mercadopago import SDK
from mercadopago.config import RequestOptions
from mercadopago.http import HttpClient


BASE_URL = "https://api.mercadopago.com"


class RecordingHttpClient(HttpClient):
    """Record HTTP calls without opening a session or reaching the API."""

    def __init__(self):
        self.calls = []

    def request(self, method, url, maxretries=None, **kwargs):
        self.calls.append((method, url, maxretries, kwargs))
        return {"status": 200, "response": {"id": "refund-123", "status": "created"}}


@pytest.fixture
def point_and_transport():
    transport = RecordingHttpClient()
    return SDK("offline-token", http_client=transport).point(), transport


def test_create_refund_intent_serializes_payment_id_and_optional_amount(point_and_transport):
    point, transport = point_and_transport
    options = RequestOptions(custom_headers={"X-Test-Override": "yes"})

    result = point.create_refund_intent("device-1", 98765, 12.5, request_options=options)

    assert result == {"status": 200, "response": {"id": "refund-123", "status": "created"}}
    method, url, retries, arguments = transport.calls[-1]
    assert method == "POST"
    assert url == BASE_URL + "/point/integration-api/devices/device-1/refund"
    assert json.loads(arguments["data"]) == {"payment_id": 98765, "amount": 12.5}
    assert arguments["params"] is None
    assert arguments["headers"]["Authorization"] == "Bearer offline-token"
    assert arguments["headers"]["Content-type"] == "application/json"
    assert arguments["headers"]["X-Test-Override"] == "yes"
    assert arguments["timeout"] == options.connection_timeout
    assert retries == options.max_retries


@pytest.mark.parametrize(
    ("amount", "expected"),
    [(None, {"payment_id": 98765}), (0, {"payment_id": 98765, "amount": 0})],
)
def test_create_refund_intent_omits_only_missing_amount(point_and_transport, amount, expected):
    point, transport = point_and_transport

    point.create_refund_intent("device-1", 98765, amount=amount)

    assert json.loads(transport.calls[-1][3]["data"]) == expected


def test_cancel_refund_intent_uses_device_scoped_delete(point_and_transport):
    point, transport = point_and_transport
    options = RequestOptions(custom_headers={"X-Test-Override": "yes"})

    result = point.cancel_refund_intent("device-1", "refund-123", request_options=options)

    assert result == {"status": 200, "response": {"id": "refund-123", "status": "created"}}
    method, url, retries, arguments = transport.calls[-1]
    assert method == "DELETE"
    assert url == BASE_URL + "/point/integration-api/devices/device-1/refund/refund-123"
    assert arguments["params"] is None
    assert arguments["headers"]["X-Test-Override"] == "yes"
    assert arguments["timeout"] == options.connection_timeout
    assert retries == options.max_retries


def test_get_refund_intent_uses_global_refund_path(point_and_transport):
    point, transport = point_and_transport
    options = RequestOptions(custom_headers={"X-Test-Override": "yes"})

    result = point.get_refund_intent("refund-123", request_options=options)

    assert result == {"status": 200, "response": {"id": "refund-123", "status": "created"}}
    method, url, retries, arguments = transport.calls[-1]
    assert method == "GET"
    assert url == BASE_URL + "/point/integration-api/refund/refund-123"
    assert arguments["params"] is None
    assert arguments["headers"]["X-Test-Override"] == "yes"
    assert arguments["timeout"] == options.connection_timeout
    assert retries == options.max_retries
