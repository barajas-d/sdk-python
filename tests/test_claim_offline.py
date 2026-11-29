"""Offline transport-contract tests for the JSON Claims resource."""

import json

import pytest

from mercadopago import SDK
from mercadopago.config import RequestOptions
from mercadopago.core import MPBase
from mercadopago.http import HttpClient
from mercadopago.resources.claim import Claim


BASE_URL = "https://api.mercadopago.com/post-purchase/v1/claims"


def test_claim_is_exported_from_resources():
    """The package's advertised Claim export resolves to the SDK resource."""
    from mercadopago.resources import Claim as PublicClaim

    assert PublicClaim is Claim


class RecordingHttpClient(HttpClient):
    """Return a fixed raw response and record calls without opening a session."""

    def __init__(self):
        self.calls = []
        self.result = {"status": 200, "response": {"untouched": [1, None]}}

    def get(self, url, headers, params=None, timeout=None, maxretries=None):
        self.calls.append(("GET", url, headers, params, None, timeout, maxretries))
        return self.result

    def post(self, url, headers, data=None, params=None, timeout=None,
             maxretries=None):
        self.calls.append(("POST", url, headers, params, data, timeout, maxretries))
        return self.result


@pytest.fixture
def resource():
    """A public SDK resource sharing the recording transport."""
    transport = RecordingHttpClient()
    sdk = SDK("offline-token", http_client=transport)
    claim = sdk.claim()
    assert isinstance(claim, Claim)
    assert isinstance(claim, MPBase)
    return claim, transport


@pytest.mark.parametrize(
    ("method", "args", "suffix"),
    [
        ("get_reason", ("delivery",), "/reasons/delivery"),
        ("search", (), "/search"),
        ("get", (123,), "/123"),
        ("get_file", (123, "receipt.pdf"), "/123/attachments/receipt.pdf"),
        ("get_evidence", (123,), "/123/evidences"),
        ("get_expected_resolutions", (123,), "/123/expected-resolutions"),
        ("get_messages", (123,), "/123/messages"),
        ("get_history", (123,), "/123/status_history"),
    ],
)
def test_get_operations_use_json_transport_and_preserve_result(
        resource, method, args, suffix):
    """Every documented read endpoint returns the HTTP client's raw dict."""
    claim, transport = resource
    response = getattr(claim, method)(*args)
    assert response is transport.result
    assert transport.calls == [
        ("GET", BASE_URL + suffix, transport.calls[0][2], None, None,
         transport.calls[0][5], transport.calls[0][6])
    ]
    assert transport.calls[0][2]["Authorization"] == "Bearer offline-token"
    assert transport.calls[0][2]["Content-type"] == "application/json"


def test_search_forwards_filters_and_request_options(resource):
    """Search filters are query parameters, not an encoded request body."""
    claim, transport = resource
    filters = {"id": 123, "type": "claims", "stage": "dispute",
               "status": "opened", "limit": 10, "offset": 5}
    options = RequestOptions(custom_headers={"X-Trace": "claims-offline"})
    assert claim.search(filters=filters, request_options=options) is transport.result
    verb, url, headers, params, data, _, _ = transport.calls[0]
    assert (verb, url, params, data) == ("GET", BASE_URL + "/search", filters, None)
    assert headers["X-Trace"] == "claims-offline"
    assert headers["Authorization"] == "Bearer offline-token"
    with pytest.raises(ValueError):
        claim.search(filters="status=opened")
    assert len(transport.calls) == 1


@pytest.mark.parametrize(
    ("method", "body", "suffix"),
    [
        ("upload_shipping_evidence",
         {"type": "tracking_code", "value": "TRACK-123"},
         "/123/actions/evidences"),
        ("send_message", {"text": "Shipment is on its way"},
         "/123/actions/send-message"),
    ],
)
def test_json_actions_send_body_not_query(resource, method, body, suffix):
    """Shipping evidence and messages are JSON POST actions."""
    claim, transport = resource
    assert getattr(claim, method)(123, body) is transport.result
    verb, url, headers, params, data, _, _ = transport.calls[0]
    assert (verb, url, params) == ("POST", BASE_URL + suffix, None)
    assert json.loads(data) == body
    assert headers["Content-type"] == "application/json"
    assert headers["Authorization"] == "Bearer offline-token"


def test_mediation_posts_without_body_or_query(resource):
    """Escalation is a POST action without a fabricated JSON payload."""
    claim, transport = resource
    assert claim.request_mediation(123) is transport.result
    verb, url, headers, params, data, _, _ = transport.calls[0]
    assert (verb, url, params, data) == (
        "POST", BASE_URL + "/123/actions/open-dispute", None, None)
    assert headers["Authorization"] == "Bearer offline-token"


def test_message_application_id_is_optional_query_parameter(resource):
    """application_id belongs in the query, not the message JSON body."""
    claim, transport = resource
    message = {"text": "Hello", "attachments": ["file-1"]}
    options = RequestOptions(custom_headers={"X-Trace": "send-message"})
    assert claim.send_message(123, message, application_id="app-456",
                              request_options=options) is transport.result
    verb, url, headers, params, data, _, _ = transport.calls[0]
    assert (verb, url, params) == (
        "POST", BASE_URL + "/123/actions/send-message",
        {"application_id": "app-456"})
    assert json.loads(data) == message
    assert headers["X-Trace"] == "send-message"
    assert headers["Authorization"] == "Bearer offline-token"


def test_file_endpoint_returns_metadata_not_binary(resource):
    """The attachments endpoint is a JSON metadata GET, not a download."""
    claim, transport = resource
    transport.result = {"status": 200, "response": {
        "file_id": "file-1", "file_name": "proof.pdf",
        "content_type": "application/pdf"}}
    response = claim.get_file(123, "proof.pdf")
    assert response is transport.result
    assert transport.calls[0][0:2] == (
        "GET", BASE_URL + "/123/attachments/proof.pdf")
    assert response["response"]["content_type"] == "application/pdf"


def test_resource_factory_accepts_per_resource_options():
    """SDK factory passes its options to MPBase without network access."""
    transport = RecordingHttpClient()
    sdk = SDK("offline-token", http_client=transport)
    options = RequestOptions(custom_headers={"X-Trace": "resource"})
    claim = sdk.claim(request_options=options)
    assert claim.request_options is options
    assert claim.get(123) is transport.result
    assert transport.calls[0][2]["X-Trace"] == "resource"
    assert transport.calls[0][2]["Authorization"] == "Bearer offline-token"
