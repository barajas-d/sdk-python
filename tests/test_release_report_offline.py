"""Offline contract tests for the JSON releases-report resource.

The fake transport intercepts HttpClient.request, so these tests never need
credentials or make a network request.
"""

import json

import pytest

from mercadopago import SDK
from mercadopago.config import RequestOptions
from mercadopago.http import HttpClient
from mercadopago.resources import ReleaseReport


BASE_URL = "https://api.mercadopago.com/v1/account/release_report"


class FakeHttpClient(HttpClient):
    """Record calls through the real HTTP verb helpers without issuing I/O."""

    def __init__(self):
        self.calls = []

    def request(self, method, url, maxretries=None, **kwargs):
        self.calls.append({"method": method, "url": url,
                           "maxretries": maxretries, **kwargs})
        if method == "DELETE":
            return {"status": 204, "response": None}
        return {"status": 200, "response": {"id": "example", "status": "done"}}


@pytest.fixture
def report():
    """Use an inert token, which is never sent outside the fake transport."""
    transport = FakeHttpClient()
    sdk = SDK("offline-token", http_client=transport)
    resource = sdk.release_report()
    assert isinstance(resource, ReleaseReport)
    assert resource.request_options is sdk.request_options
    return resource, transport, sdk


@pytest.mark.parametrize(
    ("operation", "method", "suffix"),
    [
        (lambda r: r.get(), "GET", ""),
        (lambda r: r.get_config(), "GET", "/config"),
        (lambda r: r.list_scheduled(), "GET", "/list"),
        (lambda r: r.disable_schedule(), "DELETE", "/schedule"),
        (lambda r: r.enable_schedule(), "POST", "/schedule"),
        (lambda r: r.get_task("task-123"), "GET", "/task/task-123"),
    ],
)
def test_json_operations_use_distinct_verbs_and_paths(report, operation, method, suffix):
    resource, transport, _ = report
    response = operation(resource)
    call, = transport.calls
    assert (call["method"], call["url"]) == (method, BASE_URL + suffix)
    assert call.get("params") is None
    assert call.get("data") is None
    assert response == ({"status": 204, "response": None} if method == "DELETE"
                        else {"status": 200, "response": {"id": "example", "status": "done"}})


@pytest.mark.parametrize(
    ("operation", "method", "suffix", "body"),
    [
        (lambda r, body: r.create(body), "POST", "",
         {"begin_date": "2026-01-01T00:00:00Z", "end_date": "2026-01-31T23:59:59Z"}),
        (lambda r, body: r.create_config(body), "POST", "/config",
         {"columns": ["DATE", "SOURCE_ID"], "frequency": "daily"}),
        (lambda r, body: r.update_config(body), "PUT", "/config",
         {"columns": ["DATE"], "frequency": "monthly"}),
    ],
)
def test_body_operations_send_json_in_the_correct_role(report, operation, method, suffix, body):
    resource, transport, _ = report
    result = operation(resource, body)
    call, = transport.calls
    assert (call["method"], call["url"]) == (method, BASE_URL + suffix)
    assert json.loads(call["data"]) == body
    assert call.get("params") is None
    assert call["headers"]["Content-type"] == "application/json"
    assert result == {"status": 200, "response": {"id": "example", "status": "done"}}


def test_search_forwards_date_filters_as_query_parameters(report):
    resource, transport, _ = report
    filters = {"begin_date": "2026-01-01T00:00:00Z",
               "end_date": "2026-01-31T23:59:59Z"}
    assert resource.search(filters=filters)["status"] == 200
    call, = transport.calls
    assert (call["method"], call["url"]) == ("GET", BASE_URL + "/search")
    assert call["params"] == filters
    assert call.get("data") is None


def test_per_call_options_are_forwarded_by_every_operation(report):
    resource, transport, sdk = report
    options = RequestOptions(custom_headers={"x-test-report": "override"})
    actions = [
        lambda: resource.get(request_options=options),
        lambda: resource.create({}, request_options=options),
        lambda: resource.get_config(request_options=options),
        lambda: resource.create_config({}, request_options=options),
        lambda: resource.update_config({}, request_options=options),
        lambda: resource.list_scheduled(request_options=options),
        lambda: resource.disable_schedule(request_options=options),
        lambda: resource.enable_schedule(request_options=options),
        lambda: resource.search(filters={}, request_options=options),
        lambda: resource.get_task("task-123", request_options=options),
    ]
    for action in actions:
        action()
    assert len(transport.calls) == len(actions)
    for call in transport.calls:
        assert call["headers"]["Authorization"] == "Bearer offline-token"
        assert call["headers"]["x-test-report"] == "override"
    assert sdk.release_report(options).request_options is options


@pytest.mark.parametrize("operation", ["create", "create_config", "update_config"])
def test_body_methods_require_dictionaries(report, operation):
    resource, transport, _ = report
    with pytest.raises(ValueError):
        getattr(resource, operation)("not a dictionary")
    assert transport.calls == []


def test_public_resource_exports_resolve_to_canonical_classes():
    import mercadopago.resources as resources
    from mercadopago.resources.claim import Claim
    from mercadopago.resources.release_report import ReleaseReport as CanonicalReleaseReport
    from mercadopago.resources.settlement_report import SettlementReport
    from mercadopago.resources.transaction_intent import TransactionIntent
    from mercadopago.resources.wallet_connect import WalletConnect

    for name, canonical in (
        ("Claim", Claim),
        ("ReleaseReport", CanonicalReleaseReport),
        ("SettlementReport", SettlementReport),
        ("TransactionIntent", TransactionIntent),
        ("WalletConnect", WalletConnect),
    ):
        assert name in resources.__all__
        assert getattr(resources, name) is canonical


@pytest.mark.parametrize("operation", ["create_config", "update_config"])
def test_report_config_schema_is_forwarded_unchanged(report, operation):
    resource, transport, _ = report
    config = {
        "columns": [{"key": "DATE", "alias": "transaction_date"}],
        "frequency": {"type": "daily", "hour": 10},
        "file_name_prefix": "releases_report",
    }
    response = getattr(resource, operation)(config)
    call, = transport.calls
    assert json.loads(call["data"]) == config
    assert call["url"] == BASE_URL + "/config"
    assert call["method"] == ("POST" if operation == "create_config" else "PUT")
    assert response["status"] == 200
