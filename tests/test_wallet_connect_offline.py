"""Offline transport contract for the six Wallet Connect SDK operations."""
import json

import pytest

from mercadopago import SDK
from mercadopago.config.request_options import RequestOptions
from mercadopago.core import MPBase
from mercadopago.http.http_client import HttpClient
from mercadopago.resources import WalletConnect


class RecordingClient(HttpClient):
    """Capture requests without opening an HTTP session."""

    def __init__(self):
        self.calls = []
        self.result = {"status": 200, "response": {"id": "unchanged"}}

    def get(self, **kwargs):
        self.calls.append(("GET", kwargs))
        return self.result

    def post(self, **kwargs):
        self.calls.append(("POST", kwargs))
        return self.result

    def delete(self, **kwargs):
        self.calls.append(("DELETE", kwargs))
        return self.result


@pytest.fixture
def wallet():
    """Provide an SDK-bound resource using a strictly local transport."""
    client = RecordingClient()
    sdk = SDK("offline-token", http_client=client)
    resource = sdk.wallet_connect()
    assert isinstance(resource, WalletConnect)
    assert isinstance(resource, MPBase)
    assert resource.request_options is sdk.request_options
    assert sdk.payment().request_options is sdk.request_options
    assert sdk.customer().request_options is sdk.request_options
    return sdk, client, resource


def assert_call(client, verb, path, *, body=None, params=None, extra_headers=None):
    """Check transport arguments and preserve the HTTP client's envelope."""
    assert len(client.calls) == 1
    actual_verb, args = client.calls.pop()
    assert actual_verb == verb
    assert args["url"] == "https://api.mercadopago.com" + path
    assert args["params"] == params
    assert args["headers"]["Authorization"] == "Bearer offline-token"
    assert args["timeout"] == 60.0
    assert args["maxretries"] == 3
    if verb != "DELETE":
        assert args["headers"]["Content-type"] == "application/json"
    if verb == "POST":
        assert json.loads(args["data"]) == body
    else:
        assert "data" not in args
    for header, value in (extra_headers or {}).items():
        assert args["headers"][header] == value
    if extra_headers and "x-payer-token" in extra_headers:
        assert "x-payer-token" not in (body or {})
        assert params is None


def test_create_agreement(wallet):
    _, client, resource = wallet
    body = {"return_uri": "https://example.test/return", "external_flow_id": "flow-1",
            "external_user": {"id": "user-1"}, "agreement_data": {"description": "wallet"}}
    result = resource.create_agreement(body)
    assert result is client.result
    assert_call(client, "POST", "/v2/wallet_connect/agreements", body=body)


def test_agreement_optional_query_and_header(wallet):
    sdk, client, _ = wallet
    options = RequestOptions(platform_id="platform-1", connection_timeout=12.0,
                             max_retries=1, custom_headers={"X-Trace": "offline"})
    resource = sdk.wallet_connect(options)
    assert resource.request_options is options
    body = {"return_uri": "https://example.test/return", "external_flow_id": "flow-2"}
    result = resource.create_agreement(body, client_id="app-1")
    assert result is client.result
    assert_call(client, "POST", "/v2/wallet_connect/agreements", body=body,
                params={"client.id": "app-1"}, extra_headers={"x-platform-id": "platform-1",
                                                            "X-Trace": "offline"})
    result = resource.get_agreement("agreement-1", client_id="app-1")
    assert result is client.result
    assert_call(client, "GET", "/v2/wallet_connect/agreements/agreement-1",
                params={"client.id": "app-1"}, extra_headers={"x-platform-id": "platform-1"})
    result = resource.delete_agreement("agreement-1", client_id="app-1")
    assert result is client.result
    assert_call(client, "DELETE", "/v2/wallet_connect/agreements/agreement-1",
                params={"client.id": "app-1"}, extra_headers={"x-platform-id": "platform-1"})


def test_get_and_delete_agreement_without_optional_fields(wallet):
    _, client, resource = wallet
    assert resource.get_agreement("a-2") is client.result
    assert_call(client, "GET", "/v2/wallet_connect/agreements/a-2")
    assert resource.delete_agreement("a-2") is client.result
    assert_call(client, "DELETE", "/v2/wallet_connect/agreements/a-2")


def test_create_payer_token(wallet):
    _, client, resource = wallet
    assert resource.create_payer_token("agreement-1", {"code": "auth-code"}) is client.result
    assert_call(client, "POST", "/v2/wallet_connect/agreements/agreement-1/payer_token",
                body={"code": "auth-code"})


@pytest.mark.parametrize("method,path,body", [
    ("validate_coupon", "/v2/wallet_connect/coupons", {"id": "coupon-1"}),
    ("create_discount", "/v2/wallet_connect/discounts",
     {"coupon": "coupon-1", "amount": 100.5}),
])
def test_coupon_and_discount_token_is_header(wallet, method, path, body):
    _, client, resource = wallet
    result = getattr(resource, method)(body, payer_token="payer-secret")
    assert result is client.result
    assert_call(client, "POST", path, body=body,
                extra_headers={"x-payer-token": "payer-secret"})
