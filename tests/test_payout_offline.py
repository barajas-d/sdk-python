"""Offline contract tests for the Payout API (Argentina and Mexico only)."""
import json

import pytest

from mercadopago import SDK
from mercadopago.config import RequestOptions
from mercadopago.core import MPBase
from mercadopago.http import HttpClient
from mercadopago.resources import Payout


class FakeHttpClient(HttpClient):
    """Record requests and return transport-shaped replies without making a call."""

    def __init__(self):
        self.calls = []
        self.result = {"status": 201, "response": None}

    def post(self, url, headers, data=None, params=None, timeout=None, maxretries=None):
        self.calls.append(("POST", url, headers, data, params, timeout, maxretries))
        return self.result

    def get(self, url, headers, params=None, timeout=None, maxretries=None):
        self.calls.append(("GET", url, headers, None, params, timeout, maxretries))
        return self.result

    def put(self, url, headers, data=None, params=None, timeout=None, maxretries=None):
        self.calls.append(("PUT", url, headers, data, params, timeout, maxretries))
        return self.result


@pytest.fixture
def client():
    """Construct an SDK with a synthetic token and an isolated transport."""
    transport = FakeHttpClient()
    return SDK("offline-token", http_client=transport), transport


def test_payout_is_public_sdk_resource(client):
    sdk, transport = client
    payout = sdk.payout()
    assert isinstance(payout, Payout)
    assert isinstance(payout, MPBase)
    assert payout.request_options is sdk.request_options
    assert sdk.payout(RequestOptions(access_token="other-token")).request_options.access_token == "other-token"
    assert transport.calls == []


def test_create_batch_preserves_json_and_per_call_options(client):
    sdk, transport = client
    body = {
        "external_reference": "batch-123",
        "transactions": [{
            "amount": 12.5,
            "beneficiary": {"id": "receiver-2"},
            "currency_id": "ARS",
            "payment_method_id": "account_money",
        }],
    }
    options = RequestOptions(custom_headers={"X-Request-ID": "offline-1"})
    result = sdk.payout().create(body, request_options=options)
    assert result is transport.result
    method, url, headers, data, params, timeout, maxretries = transport.calls.pop()
    assert (method, url) == ("POST", "https://api.mercadopago.com/v1/payouts")
    assert json.loads(data) == body
    assert params is None
    assert headers["Authorization"] == "Bearer offline-token"
    assert headers["Content-type"] == "application/json"
    assert headers["X-Request-ID"] == "offline-1"
    assert timeout == options.connection_timeout
    assert maxretries == options.max_retries
    assert body["transactions"][0]["amount"] == 12.5


def test_list_transactions_keeps_payout_identifier_and_transport_result(client):
    sdk, transport = client
    transport.result = {"status": 200, "response": None}
    result = sdk.payout().list_transactions("batch-123")
    assert result is transport.result
    method, url, headers, data, params, _, _ = transport.calls.pop()
    assert (method, url) == (
        "GET", "https://api.mercadopago.com/v1/payouts/batch-123/transactions"
    )
    assert data is None and params is None
    assert headers["Authorization"] == "Bearer offline-token"


def test_cancel_transaction_keeps_both_identifiers_without_body(client):
    sdk, transport = client
    transport.result = {"status": 200, "response": None}
    result = sdk.payout().cancel_transaction("batch-123", "transfer-456")
    assert result is transport.result
    method, url, headers, data, params, _, _ = transport.calls.pop()
    assert (method, url) == (
        "PUT",
        "https://api.mercadopago.com/v1/payouts/batch-123/transactions/transfer-456/cancel",
    )
    assert data is None and params is None
    assert headers["Authorization"] == "Bearer offline-token"
