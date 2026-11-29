"""Offline contract tests for the JSON claim endpoints and SDK facade."""
import json

import pytest

from mercadopago.config import RequestOptions
from mercadopago.http import HttpClient
from mercadopago.resources import Claim
from mercadopago.sdk import SDK


BASE = "https://api.mercadopago.com/post-purchase/v1/claims"


class RecordingClient(HttpClient):
    """Record the calls made through MPBase without opening a connection."""

    def __init__(self):
        self.calls = []
        self.result = {"status": 200, "response": {"id": 123}}

    def get(self, url, headers, params=None, timeout=None, maxretries=None):
        self.calls.append(("GET", url, params, None, headers, timeout, maxretries))
        return self.result

    def post(self, url, headers, data=None, params=None, timeout=None, maxretries=None):
        self.calls.append(("POST", url, params, data, headers, timeout, maxretries))
        return self.result


@pytest.fixture
def resource():
    transport = RecordingClient()
    sdk = SDK("OFFLINE_TOKEN", http_client=transport)
    return sdk.claim(), transport, sdk


def assert_call(transport, method, path, *, params=None, body=None):
    """Check the exact wire method, URI, query and JSON body."""
    verb, url, query, data, headers, _, _ = transport.calls[-1]
    assert (verb, url, query) == (method, BASE + path, params)
    assert (json.loads(data) if data is not None else None) == body
    assert headers["Authorization"] == "Bearer OFFLINE_TOKEN"
    assert headers["Content-type"] == "application/json"


@pytest.mark.parametrize("invoke,method,path,params,body", [
    (lambda claim: claim.get_reason("reason-1"), "GET", "/reasons/reason-1", None, None),
    (lambda claim: claim.search(), "GET", "/search", None, None),
    (lambda claim: claim.get(123), "GET", "/123", None, None),
    (lambda claim: claim.upload_shipping_evidence(123, {"type": "tracking_code", "value": "TRACK-1"}),
     "POST", "/123/actions/evidences", None, {"type": "tracking_code", "value": "TRACK-1"}),
    (lambda claim: claim.request_mediation(123), "POST", "/123/actions/open-dispute", None, None),
    (lambda claim: claim.send_message(123, {"message": "Hello", "attachments": ["file-1"]}),
     "POST", "/123/actions/send-message", None,
     {"message": "Hello", "attachments": ["file-1"]}),
    (lambda claim: claim.get_file(123, "proof.pdf"), "GET", "/123/attachments/proof.pdf", None, None),
    (lambda claim: claim.get_evidence(123), "GET", "/123/evidences", None, None),
    (lambda claim: claim.get_expected_resolutions(123), "GET", "/123/expected-resolutions", None, None),
    (lambda claim: claim.get_messages(123), "GET", "/123/messages", None, None),
    (lambda claim: claim.get_history(123), "GET", "/123/status_history", None, None),
])
def test_all_documented_claim_routes(resource, invoke, method, path, params, body):
    claim, transport, _ = resource
    response = {"status": 200, "response": [{"id": 123}]}
    transport.result = response
    assert invoke(claim) is response
    assert_call(transport, method, path, params=params, body=body)


def test_search_uses_only_query_filters(resource):
    claim, transport, _ = resource
    filters = {"id": 123, "type": "claims", "stage": "claim",
               "status": "opened", "limit": 0, "offset": 0}
    claim.search(filters=filters)
    assert_call(transport, "GET", "/search", params=filters)


def test_send_message_application_id_is_optional_query_not_body(resource):
    claim, transport, _ = resource
    message = {"message": "A message", "attachments": ["file-1"]}
    claim.send_message(123, message, application_id="app-1")
    assert_call(transport, "POST", "/123/actions/send-message",
                params={"application_id": "app-1"}, body=message)


@pytest.mark.parametrize("invoke,path,status", [
    (lambda claim: claim.upload_shipping_evidence(123, {"type": "proof_of_delivery", "value": "signed"}),
     "/123/actions/evidences", 201),
    (lambda claim: claim.request_mediation(123), "/123/actions/open-dispute", 200),
    (lambda claim: claim.send_message(123, {"message": "Hi"}),
     "/123/actions/send-message", 201),
])
def test_empty_success_envelope_is_preserved(resource, invoke, path, status):
    claim, transport, _ = resource
    transport.result = {"status": status, "response": None}
    assert invoke(claim) is transport.result
    assert transport.calls[-1][1] == BASE + path


def test_attachment_metadata_is_json_not_binary(resource):
    claim, transport, _ = resource
    metadata = {"file_id": "f1", "file_name": "proof.pdf", "content_type": "application/pdf"}
    transport.result = {"status": 200, "response": metadata}
    assert claim.get_file(123, "proof.pdf") is transport.result
    assert_call(transport, "GET", "/123/attachments/proof.pdf")


def test_facade_exposes_claim_with_shared_transport_and_overrides(resource):
    claim, transport, sdk = resource
    assert isinstance(claim, Claim)
    assert claim.request_options is sdk.request_options
    override = RequestOptions(custom_headers={"x-test-header": "one"})
    custom = sdk.claim(request_options=override)
    assert isinstance(custom, Claim)
    assert custom.request_options is override
    custom.get(123, request_options=override)
    assert transport.calls[-1][4]["x-test-header"] == "one"
    assert transport.calls[-1][4]["Authorization"] == "Bearer OFFLINE_TOKEN"
    assert_call(transport, "GET", "/123")
