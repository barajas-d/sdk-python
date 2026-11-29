"""Offline contract tests for retrieving a MercadoPago store."""

import json

from mercadopago import SDK
from mercadopago.config import RequestOptions
from mercadopago.http import HttpClient


class RecordingHttpClient(HttpClient):
    """Record GETs and return an already-decoded HTTP client response."""

    def __init__(self):
        self.calls = []

    def get(self, url, params=None, headers=None, timeout=None, maxretries=None):
        self.calls.append({
            "method": "GET",
            "url": url,
            "params": params,
            "headers": headers,
            "timeout": timeout,
            "maxretries": maxretries,
        })
        return {"status": 200, "response": json.loads('{"id": "store-123", "name": "Main"}')}


def test_store_get_uses_stores_endpoint_and_returns_decoded_json():
    """Store retrieval is a GET, not a Point device payment-intent request."""
    from mercadopago.resources.store import Store

    transport = RecordingHttpClient()
    sdk = SDK("OFFLINE_TOKEN", http_client=transport)
    options = RequestOptions(custom_headers={"X-Test-Request": "store-get"})

    store = sdk.store()
    assert isinstance(store, Store)
    result = store.get("store-123", request_options=options)

    assert len(transport.calls) == 1
    call = transport.calls[0]
    assert call["method"] == "GET"
    assert call["url"] == "https://api.mercadopago.com/stores/store-123"
    assert call["params"] is None
    assert call["headers"]["Authorization"] == "Bearer OFFLINE_TOKEN"
    assert call["headers"]["X-Test-Request"] == "store-get"
    assert result == {"status": 200, "response": {"id": "store-123", "name": "Main"}}
