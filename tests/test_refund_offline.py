"""Offline transport tests for payment refunds."""

import json

from mercadopago import SDK
from mercadopago.config import RequestOptions
from mercadopago.http import HttpClient


class FakeHttpClient(HttpClient):
    """Capture refund requests without opening a network connection."""

    def __init__(self):
        self.calls = []
        self.result = {"status": 200, "response": {"id": 42, "payment_id": 123}}

    def get(self, url, headers, params=None, timeout=None, maxretries=None):
        self.calls.append(("GET", url, headers, params, timeout, maxretries))
        return self.result

    def post(self, url, headers, data=None, params=None, timeout=None, maxretries=None):
        self.calls.append(("POST", url, headers, data, params, timeout, maxretries))
        return self.result


def test_get_refund_uses_payment_and_refund_ids_and_returns_raw_result():
    client = FakeHttpClient()
    sdk = SDK("offline-token", http_client=client)
    options = RequestOptions(custom_headers={"X-Test-Refund": "override"})

    result = sdk.refund().get(123, "42", request_options=options)

    assert result is client.result
    method, url, headers, params, timeout, maxretries = client.calls[0]
    assert method == "GET"
    assert url == "https://api.mercadopago.com/v1/payments/123/refunds/42"
    assert params is None
    assert headers["Authorization"] == "Bearer offline-token"
    assert headers["Content-type"] == "application/json"
    assert headers["X-Test-Refund"] == "override"
    assert timeout == options.connection_timeout
    assert maxretries == options.max_retries
    assert len(client.calls) == 1


def test_list_and_create_refunds_keep_their_existing_endpoints():
    client = FakeHttpClient()
    refund = SDK("offline-token", http_client=client).refund()

    assert refund.list_all("123") is client.result
    assert client.calls[0][0:2] == (
        "GET", "https://api.mercadopago.com/v1/payments/123/refunds"
    )

    assert refund.create(123, {"amount": 10.5}) is client.result
    method, url, _, data, params, _, _ = client.calls[1]
    assert method == "POST"
    assert url == "https://api.mercadopago.com/v1/payments/123/refunds"
    assert json.loads(data) == {"amount": 10.5}
    assert params is None

    assert refund.create(123) is client.result
    assert client.calls[2][0:2] == (
        "POST", "https://api.mercadopago.com/v1/payments/123/refunds"
    )
    assert client.calls[2][3] is None
