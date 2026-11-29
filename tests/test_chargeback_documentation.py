"""Offline tests for updating chargeback documentation through the SDK."""

import json
from unittest.mock import Mock

import mercadopago
from mercadopago.config import RequestOptions
from mercadopago.http import HttpClient


def test_chargeback_update_sends_files_as_json_and_returns_transport_response():
    transport = Mock(spec=HttpClient)
    response = {"status": 200, "response": {"id": "cb-42", "files": []}}
    transport.put.return_value = response
    sdk = mercadopago.SDK("TEST_ACCESS_TOKEN", http_client=transport)
    files = [
        {
            "name": "receipt.pdf",
            "url": "https://example.com/receipt.pdf",
            "description": "Proof of delivery",
        }
    ]
    body = {"files": files}

    result = sdk.chargeback().update("cb-42", body)

    assert result is response
    transport.put.assert_called_once()
    call = transport.put.call_args.kwargs
    assert call["url"] == "https://api.mercadopago.com/v1/chargebacks/cb-42"
    assert json.loads(call["data"]) == body
    assert call["params"] is None
    assert call["headers"]["Content-type"] == "application/json"
    assert call["headers"]["Authorization"] == "Bearer TEST_ACCESS_TOKEN"
    assert call["timeout"] == 60.0
    assert call["maxretries"] == 3
    transport.post.assert_not_called()
    transport.get.assert_not_called()


def test_chargeback_update_forwards_per_call_request_options():
    transport = Mock(spec=HttpClient)
    response = {"status": 200, "response": None}
    transport.put.return_value = response
    sdk = mercadopago.SDK("DEFAULT_TOKEN", http_client=transport)
    options = RequestOptions(
        access_token="OVERRIDE_TOKEN",
        connection_timeout=5.0,
        max_retries=1,
        custom_headers={"x-idempotency-key": "fixed-key"},
    )

    result = sdk.chargeback().update(123, {"files": []}, request_options=options)

    assert result is response
    transport.put.assert_called_once()
    call = transport.put.call_args.kwargs
    assert call["url"] == "https://api.mercadopago.com/v1/chargebacks/123"
    assert json.loads(call["data"]) == {"files": []}
    assert call["headers"]["Authorization"] == "Bearer OVERRIDE_TOKEN"
    assert call["headers"]["x-idempotency-key"] == "fixed-key"
    assert call["headers"]["Content-type"] == "application/json"
    assert call["timeout"] == 5.0
    assert call["maxretries"] == 1
