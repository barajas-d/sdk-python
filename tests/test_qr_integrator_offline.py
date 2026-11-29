"""Offline QR integrator configuration request tests."""
import json

import pytest

from mercadopago.config import RequestOptions
from mercadopago.http import HttpClient
from mercadopago.resources import QRIntegrator


class RecordingClient(HttpClient):
    """Record HTTP requests without opening a connection."""

    def __init__(self):
        self.calls = []

    def get(self, url, headers, params=None, timeout=None, maxretries=None):
        self.calls.append(("GET", url, headers, params, timeout, maxretries))
        return {"status": 200, "response": {"callback_url": "https://example.test/qr"}}

    def request(self, method, url, maxretries=None, **kwargs):
        self.calls.append((method, url, maxretries, kwargs))
        return {"status": 200, "response": None}


@pytest.fixture
def resource():
    """Provide a QR resource backed by a local transport and dummy token."""
    transport = RecordingClient()
    return QRIntegrator(RequestOptions(access_token="offline-token"), transport), transport


def test_get_integrator_configuration(resource):
    qr, transport = resource
    options = RequestOptions(
        custom_headers={"X-Test": "get"}, connection_timeout=4.0, max_retries=1
    )

    result = qr.get(request_options=options)

    assert result == {"status": 200, "response": {"callback_url": "https://example.test/qr"}}
    method, url, headers, params, timeout, retries = transport.calls[0]
    assert method == "GET"
    assert url == "https://api.mercadopago.com/instore/integrator"
    assert params is None
    assert headers["Authorization"] == "Bearer offline-token"
    assert headers["Content-type"] == "application/json"
    assert headers["X-Test"] == "get"
    assert timeout == 4.0
    assert retries == 1


def test_patch_integrator_callback_url(resource):
    qr, transport = resource
    options = RequestOptions(
        custom_headers={"X-Test": "patch"}, connection_timeout=5.0, max_retries=2
    )

    result = qr.update("https://example.test/events", request_options=options)

    assert result == {"status": 200, "response": None}
    method, url, retries, kwargs = transport.calls[0]
    assert method == "PATCH"
    assert url == "https://api.mercadopago.com/instore/integrator"
    assert json.loads(kwargs["data"]) == {"callback_url": "https://example.test/events"}
    assert kwargs["headers"]["Authorization"] == "Bearer offline-token"
    assert kwargs["headers"]["Content-type"] == "application/json"
    assert kwargs["headers"]["X-Test"] == "patch"
    assert kwargs["timeout"] == 5.0
    assert retries == 2


def test_patch_rejects_non_string_callback_without_transport(resource):
    qr, transport = resource
    with pytest.raises(ValueError, match="callback_url"):
        qr.update(None)
    assert transport.calls == []


def test_sdk_qr_integrator_factory_uses_shared_transport():
    from mercadopago import SDK

    transport = RecordingClient()
    sdk = SDK("offline-token", http_client=transport)
    qr = sdk.qr_integrator()

    assert isinstance(qr, QRIntegrator)
    assert qr.get() == {"status": 200, "response": {"callback_url": "https://example.test/qr"}}
    assert transport.calls[0][0:2] == (
        "GET", "https://api.mercadopago.com/instore/integrator"
    )
    assert transport.calls[0][2]["Authorization"] == "Bearer offline-token"


def test_patch_integrator_notification_url_only(resource):
    qr, transport = resource
    result = qr.update({"notification_url": "https://example.test/legacy"})

    assert result == {"status": 200, "response": None}
    method, url, retries, kwargs = transport.calls[0]
    assert method == "PATCH"
    assert url == "https://api.mercadopago.com/instore/integrator"
    assert json.loads(kwargs["data"]) == {
        "notification_url": "https://example.test/legacy"
    }
    assert kwargs["headers"]["Authorization"] == "Bearer offline-token"


def test_patch_integrator_both_urls_and_preserves_request_options(resource):
    qr, transport = resource
    options = RequestOptions(
        custom_headers={"X-Test": "both"}, connection_timeout=6.0, max_retries=1
    )
    payload = {
        "callback_url": "https://example.test/events",
        "notification_url": "https://example.test/legacy",
    }

    result = qr.update(payload, request_options=options)

    assert result == {"status": 200, "response": None}
    assert options.access_token is None
    method, url, retries, kwargs = transport.calls[0]
    assert method == "PATCH"
    assert url == "https://api.mercadopago.com/instore/integrator"
    assert json.loads(kwargs["data"]) == payload
    assert kwargs["headers"]["Authorization"] == "Bearer offline-token"
    assert kwargs["headers"]["X-Test"] == "both"
    assert kwargs["timeout"] == 6.0
    assert retries == 1
