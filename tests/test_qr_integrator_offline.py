"""Offline transport checks for QR integrator configuration."""
import json

import pytest

import mercadopago
from mercadopago.config import RequestOptions
from mercadopago.core import MPBase
from mercadopago.http import HttpClient
from mercadopago.resources import QRIntegrator


class FakeHttpClient(HttpClient):
    """Record requests without making network calls."""

    def __init__(self):
        self.calls = []
        self.get_result = {"status": 200, "response": {"callback_url": "https://example.test/hook"}}
        self.patch_result = {"status": 200, "response": None}

    def get(self, url, headers, params=None, timeout=None, maxretries=None):
        self.calls.append(("GET", url, headers, None, params, timeout, maxretries))
        return self.get_result

    def patch(self, url, headers, data=None, params=None, timeout=None, maxretries=None):
        self.calls.append(("PATCH", url, headers, data, params, timeout, maxretries))
        return self.patch_result

    def request(self, *args, **kwargs):
        raise AssertionError("QR integrator must use the mocked GET/PATCH transport")


@pytest.fixture
def sdk_and_transport():
    transport = FakeHttpClient()
    return mercadopago.SDK("OFFLINE_TEST_TOKEN", http_client=transport), transport


def test_public_resource_and_get_envelope(sdk_and_transport):
    sdk, transport = sdk_and_transport
    resource = sdk.qr_integrator()
    assert isinstance(resource, QRIntegrator)
    assert isinstance(resource, MPBase)
    options = RequestOptions(custom_headers={"x-test-header": "get-override"})

    result = resource.get(request_options=options)

    assert result is transport.get_result
    assert result == {"status": 200, "response": {"callback_url": "https://example.test/hook"}}
    verb, url, headers, body, params, timeout, retries = transport.calls.pop()
    assert verb == "GET"
    assert url == "https://api.mercadopago.com/instore/integrator"
    assert body is None
    assert params is None
    assert headers["Authorization"] == "Bearer OFFLINE_TEST_TOKEN"
    assert headers["x-test-header"] == "get-override"
    assert timeout is not None
    assert retries is not None


@pytest.mark.parametrize("configuration", [
    {"callback_url": "https://example.test/hook"},
    {"callback_url": "https://example.test/hook",
     "notification_url": "https://example.test/legacy"},
])
def test_patch_json_body_and_unchanged_envelope(sdk_and_transport, configuration):
    sdk, transport = sdk_and_transport
    options = RequestOptions(custom_headers={"x-test-header": "patch-override"})

    result = sdk.qr_integrator().update(configuration, request_options=options)

    assert result is transport.patch_result
    assert result == {"status": 200, "response": None}
    verb, url, headers, body, params, timeout, retries = transport.calls.pop()
    assert verb == "PATCH"
    assert url == "https://api.mercadopago.com/instore/integrator"
    assert json.loads(body) == configuration
    assert params is None
    assert headers["Authorization"] == "Bearer OFFLINE_TEST_TOKEN"
    assert headers["Content-type"] == "application/json"
    assert headers["x-test-header"] == "patch-override"
    assert timeout is not None
    assert retries is not None


def test_update_rejects_non_dictionary(sdk_and_transport):
    sdk, transport = sdk_and_transport
    with pytest.raises(ValueError):
        sdk.qr_integrator().update("not a configuration")
    assert transport.calls == []
