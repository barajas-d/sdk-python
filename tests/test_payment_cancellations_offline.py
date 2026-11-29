"""Offline transport tests for the dedicated payment cancellations action."""
import json
from unittest.mock import Mock

import mercadopago
from mercadopago.config import RequestOptions
from mercadopago.http import HttpClient


def test_cancel_via_cancellations_sends_put_with_json_body():
    """The SDK sends status in the body and returns the transport envelope unchanged."""
    transport = Mock(spec=HttpClient)
    envelope = {"status": 200, "response": {"id": 123, "status": "cancelled"}}
    transport.put.return_value = envelope
    payment = mercadopago.SDK("OFFLINE_TEST_TOKEN", http_client=transport).payment()

    result = payment.cancel_via_cancellations(123)

    assert result is envelope
    transport.put.assert_called_once()
    call = transport.put.call_args
    assert set(call.kwargs) == {
        "url", "data", "params", "headers", "timeout", "maxretries"
    }
    assert call.kwargs["url"] == "https://api.mercadopago.com/v1/payments/123/cancellations"
    assert json.loads(call.kwargs["data"]) == {"status": "cancelled"}
    assert call.kwargs["params"] is None
    assert call.kwargs["headers"]["Authorization"] == "Bearer OFFLINE_TEST_TOKEN"
    assert call.kwargs["headers"]["Content-type"] == "application/json"
    assert call.kwargs["timeout"] == 60.0
    assert call.kwargs["maxretries"] == 3


def test_cancel_via_cancellations_forwards_request_options():
    """Per-call authentication, headers, timeout and retries reach the transport."""
    transport = Mock(spec=HttpClient)
    envelope = {"status": 400, "response": {"message": "not cancellable"}}
    transport.put.return_value = envelope
    payment = mercadopago.SDK("OFFLINE_DEFAULT_TOKEN", http_client=transport).payment()
    options = RequestOptions(
        access_token="OFFLINE_OVERRIDE_TOKEN",
        connection_timeout=12.0,
        max_retries=1,
        custom_headers={"x-idempotency-key": "offline-key"},
    )

    result = payment.cancel_via_cancellations("456", request_options=options)

    assert result is envelope
    transport.put.assert_called_once()
    call = transport.put.call_args
    assert call.kwargs["url"] == "https://api.mercadopago.com/v1/payments/456/cancellations"
    assert json.loads(call.kwargs["data"]) == {"status": "cancelled"}
    assert call.kwargs["params"] is None
    assert call.kwargs["headers"]["Authorization"] == "Bearer OFFLINE_OVERRIDE_TOKEN"
    assert call.kwargs["headers"]["Content-type"] == "application/json"
    assert call.kwargs["headers"]["x-idempotency-key"] == "offline-key"
    assert call.kwargs["timeout"] == 12.0
    assert call.kwargs["maxretries"] == 1
