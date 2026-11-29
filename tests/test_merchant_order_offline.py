"""Offline transport checks for QR merchant-order cashout confirmation."""

import json

import pytest

from mercadopago import SDK
from mercadopago.config import RequestOptions
from mercadopago.http import HttpClient
from mercadopago.resources.merchant_order import MerchantOrder


class RecordingHttpClient(HttpClient):
    """Record POSTs instead of connecting to the payment API."""

    def __init__(self):
        self.calls = []
        self.result = {"status": 200, "response": {"id": "123", "status": "confirmed"}}

    def post(self, url, headers, data=None, params=None, timeout=None, maxretries=None):
        self.calls.append({
            "url": url,
            "headers": headers,
            "data": data,
            "params": params,
            "timeout": timeout,
            "maxretries": maxretries,
        })
        return self.result


@pytest.mark.parametrize("status", ["confirmed", "cancelled"])
def test_confirm_cashout_qr_posts_status_in_json_body(status):
    """The order ID is a path segment and status is never a query parameter."""
    transport = RecordingHttpClient()
    sdk = SDK("offline-token", http_client=transport)
    options = RequestOptions(custom_headers={"X-Request-Test": "per-call"})

    resource = sdk.merchant_order()
    assert isinstance(resource, MerchantOrder)
    result = resource.confirm_cashout_qr(123, status, request_options=options)

    assert result is transport.result
    assert len(transport.calls) == 1
    call = transport.calls[0]
    assert call["url"] == "https://api.mercadopago.com/instore/orders/123/confirmation"
    assert json.loads(call["data"]) == {"status": status}
    assert call["params"] is None
    assert call["headers"]["Content-type"] == "application/json"
    assert call["headers"]["Authorization"] == "Bearer offline-token"
    assert call["headers"]["X-Request-Test"] == "per-call"
    assert call["timeout"] == options.connection_timeout
    assert call["maxretries"] == options.max_retries
