"""Network-free tests for the merchant order QR cashout confirmation endpoint."""

import json

import mercadopago
import pytest
from mercadopago.config import RequestOptions
from mercadopago.http import HttpClient


class RecordingHttpClient(HttpClient):
    """Capture POST calls and return a fixed SDK response envelope."""

    def __init__(self):
        self.calls = []
        self.envelope = {"status": 200, "response": {"id": "ORDER-123"}}

    def post(self, url, headers, data=None, params=None, timeout=None, maxretries=None):
        self.calls.append({
            "url": url,
            "headers": headers,
            "data": data,
            "params": params,
            "timeout": timeout,
            "maxretries": maxretries,
        })
        return self.envelope


@pytest.mark.parametrize("cashout_status", ["confirmed", "cancelled"])
def test_confirm_cashout_posts_json_and_returns_transport_envelope(cashout_status):
    """The SDK facade sends the status to the QR endpoint unchanged."""
    client = RecordingHttpClient()
    sdk = mercadopago.SDK("OFFLINE_TEST_TOKEN", http_client=client)
    options = RequestOptions(custom_headers={"x-idempotency-key": "offline-key"})

    result = sdk.merchant_order().confirm_cashout(
        "ORDER-123", {"status": cashout_status}, request_options=options
    )

    assert result is client.envelope
    assert result == {"status": 200, "response": {"id": "ORDER-123"}}
    assert len(client.calls) == 1
    call = client.calls[0]
    assert call["url"] == (
        "https://api.mercadopago.com/instore/orders/ORDER-123/confirmation"
    )
    assert json.loads(call["data"]) == {"status": cashout_status}
    assert call["params"] is None
    assert call["headers"]["Content-type"] == "application/json"
    assert call["headers"]["Authorization"] == "Bearer OFFLINE_TEST_TOKEN"
    assert call["headers"]["x-idempotency-key"] == "offline-key"


def test_confirm_cashout_rejects_non_object_without_transport_call():
    """Invalid confirmation data never reaches the HTTP client."""
    client = RecordingHttpClient()
    sdk = mercadopago.SDK("OFFLINE_TEST_TOKEN", http_client=client)

    with pytest.raises(ValueError, match="confirmation_object"):
        sdk.merchant_order().confirm_cashout("ORDER-123", "confirmed")

    assert client.calls == []
