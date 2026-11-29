"""Offline transport-contract tests for the public Payout resource."""

import json

import pytest

from mercadopago import SDK
from mercadopago.config import RequestOptions
from mercadopago.core import MPBase
from mercadopago.http import HttpClient
from mercadopago.resources import Payout


class RecordingHttpClient(HttpClient):
    """Record requests without opening a session or connecting to the API."""

    def __init__(self):
        self.calls = []
        self.result = {"status": 201, "response": {"example": "transport result"}}

    def get(self, **kwargs):
        self.calls.append(("GET", kwargs))
        return self.result

    def post(self, **kwargs):
        self.calls.append(("POST", kwargs))
        return self.result

    def put(self, **kwargs):
        self.calls.append(("PUT", kwargs))
        return self.result


@pytest.fixture
def payout_client():
    """Provide a facade-bound resource with an inert, recording transport."""
    transport = RecordingHttpClient()
    sdk = SDK("offline-token", http_client=transport)
    resource = sdk.payout()
    assert isinstance(resource, Payout)
    assert isinstance(resource, MPBase)
    assert resource.request_options is sdk.request_options
    return sdk, resource, transport


PAYOUT_BODY = {
    "external_reference": "batch-001",
    "transactions": [{
        "amount": 100.0,
        "beneficiary": {"id": "beneficiary-001"},
        "currency_id": "ARS",
        "payment_method_id": "account_money",
    }],
}

INTENT_BODY = {
    "external_reference": "intent-001",
    "point_of_interaction": {"type": "PIX"},
    "transaction": {
        "amount": 100.0,
        "currency_id": "BRL",
        "receiver": {"id": "receiver-001"},
    },
}


@pytest.mark.parametrize(
    ("action", "args", "verb", "path", "body"),
    [
        ("create_payout", (PAYOUT_BODY,), "POST", "/v1/payouts", PAYOUT_BODY),
        ("list_transactions", ("batch-42",), "GET",
         "/v1/payouts/batch-42/transactions", None),
        ("cancel_transaction", ("batch-42", "transaction-9"), "PUT",
         "/v1/payouts/batch-42/transactions/transaction-9/cancel", None),
        ("process_transaction_intent", (INTENT_BODY,), "POST",
         "/v1/transaction-intents/process", INTENT_BODY),
        ("get_transaction_intent", ("intent-42",), "GET",
         "/v1/transaction-intents/intent-42", None),
    ],
)
def test_payout_actions_forward_transport_result_and_request(
        payout_client, action, args, verb, path, body):
    """Check every documented URI, verb, JSON body and unchanged result."""
    _, resource, transport = payout_client
    response = getattr(resource, action)(*args)

    assert response is transport.result
    assert len(transport.calls) == 1
    actual_verb, request = transport.calls[0]
    assert actual_verb == verb
    assert request["url"] == resource.config.api_base_url + path
    assert request["params"] is None
    assert request["headers"]["Authorization"] == "Bearer offline-token"
    assert request["headers"]["Content-type"] == resource.config.mime_json
    assert request["timeout"] == resource.request_options.connection_timeout
    assert request["maxretries"] == resource.request_options.max_retries
    if body is None:
        # GET uses params, PUT cancellation must not manufacture a request body.
        assert "data" not in request or request["data"] is None
    else:
        assert json.loads(request["data"]) == body


@pytest.mark.parametrize(
    ("action", "args"),
    [
        ("create_payout", (PAYOUT_BODY,)),
        ("list_transactions", (123,)),
        ("cancel_transaction", (123, 456)),
        ("process_transaction_intent", (INTENT_BODY,)),
        ("get_transaction_intent", (789,)),
    ],
)
def test_payout_actions_accept_per_call_request_options(payout_client, action, args):
    """Per-call options reach MPBase without modifying the facade defaults."""
    sdk, resource, transport = payout_client
    override = RequestOptions(
        access_token="override-token",
        connection_timeout=7.0,
        max_retries=1,
        custom_headers={"X-Offline-Test": "yes"},
    )

    assert getattr(resource, action)(*args, request_options=override) is transport.result
    _, request = transport.calls[0]
    assert request["headers"]["Authorization"] == "Bearer override-token"
    assert request["headers"]["X-Offline-Test"] == "yes"
    assert request["timeout"] == 7.0
    assert request["maxretries"] == 1
    assert sdk.request_options.access_token == "offline-token"


def test_payout_factory_accepts_resource_options(payout_client):
    """The SDK factory shares its transport and honors resource-level options."""
    sdk, _, transport = payout_client
    options = RequestOptions(access_token="resource-token")
    resource = sdk.payout(request_options=options)
    assert isinstance(resource, Payout)
    assert resource.request_options is options
    assert resource.get_transaction_intent("intent-1") is transport.result
    assert transport.calls[0][1]["headers"]["Authorization"] == "Bearer resource-token"


def test_create_remains_a_compatible_alias(payout_client):
    """Both creation names use the same batch endpoint and response envelope."""
    _, resource, transport = payout_client
    assert resource.create(PAYOUT_BODY) is transport.result
    assert resource.create_payout(PAYOUT_BODY) is transport.result
    assert [verb for verb, _ in transport.calls] == ["POST", "POST"]
    for _, request in transport.calls:
        assert request["url"] == resource.config.api_base_url + "/v1/payouts"
        assert json.loads(request["data"]) == PAYOUT_BODY
