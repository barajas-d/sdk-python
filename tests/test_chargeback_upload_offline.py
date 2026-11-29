"""Offline tests for chargeback documentation upload through the SDK."""
import json

import pytest

import mercadopago
from mercadopago.config import RequestOptions
from mercadopago.http import HttpClient
from mercadopago.resources.chargeback import Chargeback
from mercadopago.core import MPBase


class RecordingHttpClient(HttpClient):
    """Record transport calls instead of contacting the payment API."""

    def __init__(self):
        self.calls = []

    def request(self, method, url, maxretries=None, **kwargs):
        self.calls.append((method, url, maxretries, kwargs))
        return {"status": 200, "response": None}


def test_chargeback_upload_uses_put_with_json_files_and_request_options():
    transport = RecordingHttpClient()
    sdk = mercadopago.SDK("offline-token", http_client=transport)
    assert isinstance(sdk.chargeback(), Chargeback)
    assert isinstance(sdk.chargeback(), MPBase)
    files = {"files": [{
        "name": "receipt.pdf",
        "description": "Proof of purchase",
        "url": "https://example.com/receipt.pdf",
    }]}
    options = RequestOptions(
        connection_timeout=12.0,
        max_retries=1,
        custom_headers={"x-idempotency-key": "upload-test"},
    )

    result = sdk.chargeback().update("CB-42", files, request_options=options)

    assert result == {"status": 200, "response": None}
    assert len(transport.calls) == 1
    method, url, retries, wire = transport.calls[0]
    assert method == "PUT"
    assert url == "https://api.mercadopago.com/v1/chargebacks/CB-42"
    assert json.loads(wire["data"]) == files
    assert wire["params"] is None
    assert wire["headers"]["Authorization"] == "Bearer offline-token"
    assert wire["headers"]["Content-type"] == "application/json"
    assert wire["headers"]["x-idempotency-key"] == "upload-test"
    assert wire["timeout"] == 12.0
    assert retries == 1


def test_chargeback_get_and_search_remain_get_requests():
    transport = RecordingHttpClient()
    resource = mercadopago.SDK("offline-token", http_client=transport).chargeback()

    resource.search({"payment_id": "PAY-1"})
    resource.get("CB-42")

    assert [(method, url) for method, url, _, _ in transport.calls] == [
        ("GET", "https://api.mercadopago.com/v1/chargebacks/search"),
        ("GET", "https://api.mercadopago.com/v1/chargebacks/CB-42"),
    ]
    assert transport.calls[0][3]["params"] == {"payment_id": "PAY-1"}
    assert transport.calls[1][3]["params"] is None


def test_chargeback_upload_rejects_non_dictionary_body():
    transport = RecordingHttpClient()
    resource = mercadopago.SDK("offline-token", http_client=transport).chargeback()

    with pytest.raises(ValueError, match="chargeback_object must be a Dictionary"):
        resource.update("CB-42", ["not a dictionary"])
    assert transport.calls == []
