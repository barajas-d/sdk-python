"""Offline transport checks for the Wallet Connect resource.

These tests never create a live payment or use credentials from the environment.
"""
import json

import pytest

from mercadopago.config.request_options import RequestOptions
from mercadopago.http.http_client import HttpClient
from mercadopago.resources.wallet_connect import WalletConnect
from mercadopago.sdk import SDK


class RecordingHttpClient(HttpClient):
    """Record requests without opening a session or accessing the network."""

    def __init__(self):
        self.calls = []

    def request(self, method, url, maxretries=None, **kwargs):
        self.calls.append((method, url, maxretries, kwargs))
        return {"status": 200, "response": {"recorded": True}}


@pytest.fixture
def client():
    """Construct a Wallet Connect resource through the public SDK factory."""
    transport = RecordingHttpClient()
    sdk = SDK("offline-token", http_client=transport)
    resource = sdk.wallet_connect()
    assert isinstance(resource, WalletConnect)
    return resource, transport


def check_call(transport, method, path, body=None, params=None, extra_headers=None):
    """Check the URL, JSON, query and headers of the last recorded call."""
    verb, url, retries, kwargs = transport.calls[-1]
    assert verb == method
    assert url.endswith(path)
    assert retries == 3
    assert kwargs["params"] == params
    headers = kwargs["headers"]
    assert headers["Authorization"] == "Bearer offline-token"
    assert headers["Accept"] == "application/json"
    if method != "DELETE":
        assert headers["Content-type"] == "application/json"
    if body is not None:
        assert json.loads(kwargs["data"]) == body
    elif method == "POST":
        assert kwargs["data"] is None
    for key, value in (extra_headers or {}).items():
        assert headers[key] == value


def test_agreement_create_get_and_delete(client):
    resource, transport = client
    options = RequestOptions(
        connection_timeout=2.0,
        max_retries=1,
        platform_id="platform-1",
        custom_headers={"X-Test": "per-call"},
    )
    body = {
        "return_uri": "https://example.org/return",
        "external_flow_id": "flow-1",
        "agreement_data": {"validation_amount": 2.5},
    }
    expected = {"status": 200, "response": {"recorded": True}}
    assert resource.create_agreement(body, client_id="client-1", request_options=options) == expected
    check_call(
        transport, "POST", "/v2/wallet_connect/agreements", body,
        {"client.id": "client-1"}, {"x-platform-id": "platform-1", "X-Test": "per-call"},
    )
    assert transport.calls[-1][2] == 1
    assert transport.calls[-1][3]["timeout"] == 2.0

    assert resource.get_agreement("agreement-1", client_id="client-1", request_options=options) == expected
    check_call(
        transport, "GET", "/v2/wallet_connect/agreements/agreement-1",
        params={"client.id": "client-1"},
        extra_headers={"x-platform-id": "platform-1"},
    )
    assert resource.delete_agreement("agreement-1", client_id="client-1", request_options=options) == expected
    check_call(
        transport, "DELETE", "/v2/wallet_connect/agreements/agreement-1",
        params={"client.id": "client-1"},
        extra_headers={"x-platform-id": "platform-1"},
    )
    assert len(transport.calls) == 3


def test_token_coupon_and_discount(client):
    resource, transport = client
    options = RequestOptions(platform_id="platform-1")
    expected = {"status": 200, "response": {"recorded": True}}
    assert resource.create_payer_token(
        "agreement-1", {"code": "auth-code"}, request_options=options,
    ) == expected
    check_call(
        transport, "POST", "/v2/wallet_connect/agreements/agreement-1/payer_token",
        {"code": "auth-code"}, extra_headers={"x-platform-id": "platform-1"},
    )
    assert resource.validate_coupon({"id": "coupon-1"}, "payer-1") == expected
    check_call(
        transport, "POST", "/v2/wallet_connect/coupons", {"id": "coupon-1"},
        extra_headers={"x-payer-token": "payer-1"},
    )
    assert resource.create_discount(
        {"coupon": "coupon-1", "amount": 100.0}, "payer-1",
    ) == expected
    check_call(
        transport, "POST", "/v2/wallet_connect/discounts",
        {"coupon": "coupon-1", "amount": 100.0},
        extra_headers={"x-payer-token": "payer-1"},
    )
    assert len(transport.calls) == 3


def test_optional_agreement_query_and_platform_header_absent(client):
    resource, transport = client
    resource.get_agreement("agreement-2")
    check_call(transport, "GET", "/v2/wallet_connect/agreements/agreement-2")
    assert "x-platform-id" not in transport.calls[-1][3]["headers"]
