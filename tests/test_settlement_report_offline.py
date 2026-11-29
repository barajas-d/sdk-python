"""Offline contract tests for the JSON settlements report resource."""

import json

import pytest

from mercadopago import SDK
from mercadopago.config import RequestOptions
from mercadopago.http import HttpClient
from mercadopago.resources import SettlementReport


BASE = "https://api.mercadopago.com/v1/account/settlement_report"
REPORT_REQUEST = {"begin_date": "2026-01-01T00:00:00Z", "end_date": "2026-01-31T23:59:59Z"}
REPORT_CONFIG = {"columns": ["DATE", "TRANSACTION_ID"], "file_name_prefix": "settlements"}


class RecordingHttpClient(HttpClient):
    """Record the wire-level arguments without opening a connection."""

    def __init__(self):
        self.calls = []

    def _record(self, method, **kwargs):
        self.calls.append((method, kwargs))
        status = 202 if method == "post" and kwargs["url"] == BASE else 200
        response = {"task_id": "task-123"} if status == 202 else {"results": []}
        return {"status": status, "response": response}

    def get(self, url, headers, params=None, timeout=None, maxretries=None):
        return self._record("get", url=url, headers=headers, params=params,
                            timeout=timeout, maxretries=maxretries)

    def post(self, url, headers, data=None, params=None, timeout=None, maxretries=None):
        return self._record("post", url=url, headers=headers, data=data,
                            params=params, timeout=timeout, maxretries=maxretries)

    def put(self, url, headers, data=None, params=None, timeout=None, maxretries=None):
        return self._record("put", url=url, headers=headers, data=data,
                            params=params, timeout=timeout, maxretries=maxretries)

    def delete(self, url, headers, params=None, timeout=None, maxretries=None):
        return self._record("delete", url=url, headers=headers, params=params,
                            timeout=timeout, maxretries=maxretries)


@pytest.fixture
def client_and_report():
    """Use an inert token and a recording transport for every API request."""
    client = RecordingHttpClient()
    sdk = SDK("OFFLINE_TOKEN", http_client=client)
    return client, sdk.settlement_report()


def test_public_resource_and_sdk_accessors(client_and_report):
    client, report = client_and_report
    assert isinstance(report, SettlementReport)
    assert not client.calls
    assert isinstance(report, SettlementReport)
    assert isinstance(SDK("OFFLINE_TOKEN", http_client=client).settlement_report(
        RequestOptions(custom_headers={"X-Source": "offline"})), SettlementReport)


@pytest.mark.parametrize(
    ("operation", "args", "expected_method", "suffix", "expected_body", "expected_query"),
    [
        ("get", (), "get", "", None, None),
        ("create", (REPORT_REQUEST,), "post", "", REPORT_REQUEST, None),
        ("get_config", (), "get", "/config", None, None),
        ("create_config", (REPORT_CONFIG,), "post", "/config", REPORT_CONFIG, None),
        ("update_config", (REPORT_CONFIG,), "put", "/config", REPORT_CONFIG, None),
        ("list_scheduled", (), "get", "/list", None, None),
        ("disable_schedule", (), "delete", "/schedule", None, None),
        ("enable_schedule", (), "post", "/schedule", None, None),
        ("search", (), "get", "/search", None, None),
        ("get_task", ("task-123",), "get", "/task/task-123", None, None),
    ],
)
def test_operations_use_documented_wire_contract(
    client_and_report, operation, args, expected_method, suffix, expected_body, expected_query
):
    client, report = client_and_report
    options = RequestOptions(custom_headers={"X-Source": "offline"})
    result = getattr(report, operation)(*args, request_options=options)
    assert len(client.calls) == 1
    method, call = client.calls[0]
    assert (method, call["url"]) == (expected_method, BASE + suffix)
    assert call["params"] == expected_query
    assert call["headers"]["Authorization"] == "Bearer OFFLINE_TOKEN"
    assert call["headers"]["X-Source"] == "offline"
    if expected_method != "delete":
        assert call["headers"]["Content-type"] == "application/json"
    if expected_method in ("post", "put"):
        assert (json.loads(call["data"]) if call["data"] is not None else None) == expected_body
    assert result == ({"status": 202, "response": {"task_id": "task-123"}}
                      if operation == "create" else {"status": 200, "response": {"results": []}})


@pytest.mark.parametrize(
    ("dates", "query"),
    [
        ({"begin_date": REPORT_REQUEST["begin_date"], "end_date": REPORT_REQUEST["end_date"]},
         REPORT_REQUEST),
        ({"begin_date": REPORT_REQUEST["begin_date"]},
         {"begin_date": REPORT_REQUEST["begin_date"]}),
        ({"end_date": REPORT_REQUEST["end_date"]},
         {"end_date": REPORT_REQUEST["end_date"]}),
    ],
)
def test_search_dates_are_query_parameters_not_body(client_and_report, dates, query):
    client, report = client_and_report
    report.search(**dates)
    method, call = client.calls[0]
    assert method == "get"
    assert call["url"] == BASE + "/search"
    assert call["params"] == query


@pytest.mark.parametrize("method", ["create", "create_config", "update_config"])
def test_report_bodies_must_be_dictionaries(client_and_report, method):
    client, report = client_and_report
    with pytest.raises(ValueError, match="Dictionary"):
        getattr(report, method)("not a dictionary")
    assert client.calls == []


def test_create_requires_both_report_dates(client_and_report):
    client, report = client_and_report
    with pytest.raises(ValueError, match="begin_date and end_date"):
        report.create({"begin_date": REPORT_REQUEST["begin_date"]})
    assert client.calls == []


def test_list_scheduled_public_method_uses_list_endpoint(client_and_report):
    client, report = client_and_report
    options = RequestOptions(custom_headers={"X-Source": "offline"})
    result = report.list_scheduled(request_options=options)
    assert client.calls == [
        ("get", {
            "url": BASE + "/list",
            "headers": client.calls[0][1]["headers"],
            "params": None,
            "timeout": options.connection_timeout,
            "maxretries": options.max_retries,
        })
    ]
    assert client.calls[0][1]["headers"]["Authorization"] == "Bearer OFFLINE_TOKEN"
    assert client.calls[0][1]["headers"]["X-Source"] == "offline"
    assert result == {"status": 200, "response": {"results": []}}
