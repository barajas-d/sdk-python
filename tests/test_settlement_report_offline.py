"""Offline transport tests for the JSON settlements report workflow."""

import json

import pytest

from mercadopago import SDK
from mercadopago.config import RequestOptions
from mercadopago.http import HttpClient
from mercadopago.resources.settlement_report import SettlementReport


BASE_URL = "https://api.mercadopago.com/v1/account/settlement_report"
DATE_FILTERS = {
    "begin_date": "2025-01-01T00:00:00Z",
    "end_date": "2025-01-31T23:59:59Z",
}
REPORT_REQUEST = dict(DATE_FILTERS)
REPORT_CONFIG = {"columns": [{"key": "DATE", "alias": "transaction_date"},
                             {"key": "TRANSACTION_ID", "alias": "transaction_id"}],
                 "frequency": {"type": "daily", "hour": 8}}


class RecordingHttpClient(HttpClient):
    """Intercept all HTTP verbs before they reach a network session."""

    def __init__(self):
        self.calls = []
        self.result = {"status": 200, "response": {"id": "offline-result"}}

    def request(self, method, url, maxretries=None, **kwargs):
        self.calls.append((method, url, maxretries, kwargs))
        return self.result


@pytest.mark.parametrize(
    ("operation", "args", "kwargs", "method", "suffix", "body", "params"),
    [
        ("get", (), {}, "GET", "", None, None),
        ("create", (REPORT_REQUEST,), {}, "POST", "", REPORT_REQUEST, None),
        ("get_config", (), {}, "GET", "/config", None, None),
        ("create_config", (REPORT_CONFIG,), {}, "POST", "/config", REPORT_CONFIG, None),
        ("update_config", (REPORT_CONFIG,), {}, "PUT", "/config", REPORT_CONFIG, None),
        ("list_scheduled", (), {}, "GET", "/list", None, None),
        ("disable_schedule", (), {}, "DELETE", "/schedule", None, None),
        ("enable_schedule", (), {}, "POST", "/schedule", None, None),
        ("search", (), {"filters": DATE_FILTERS}, "GET", "/search", None, DATE_FILTERS),
        ("get_task", (123,), {}, "GET", "/task/123", None, None),
    ],
)
def test_settlement_report_json_operation(
    operation, args, kwargs, method, suffix, body, params
):
    """Each operation has its own HTTP verb, path, and parameter placement."""
    transport = RecordingHttpClient()
    sdk = SDK("offline-token", http_client=transport)
    resource_options = RequestOptions(custom_headers={"X-Resource": "configured"})
    resource = sdk.settlement_report(request_options=resource_options)
    assert isinstance(resource, SettlementReport)
    assert resource.request_options is resource_options

    call_options = RequestOptions(custom_headers={"X-Call": "override"})
    call_options.connection_timeout = 17
    call_options.max_retries = 2
    response = getattr(resource, operation)(
        *args, request_options=call_options, **kwargs
    )

    assert response is transport.result
    assert len(transport.calls) == 1
    actual_method, url, maxretries, wire = transport.calls[0]
    assert (actual_method, url) == (method, BASE_URL + suffix)
    assert maxretries == 2
    assert wire["timeout"] == 17
    assert wire["params"] == params
    assert wire["headers"]["Authorization"] == "Bearer offline-token"
    assert wire["headers"]["X-Call"] == "override"
    if method != "DELETE":
        assert wire["headers"]["Content-type"] == "application/json"
    if method in ("POST", "PUT"):
        assert json.loads(wire["data"]) == body if body is not None else wire["data"] is None
    else:
        assert "data" not in wire


def test_settlement_report_optional_arguments_and_validation():
    """Optional filters/options are omitted; JSON request bodies require mappings."""
    transport = RecordingHttpClient()
    report = SDK("offline-token", http_client=transport).settlement_report()
    report.search()
    assert transport.calls[-1][3]["params"] is None

    for operation in ("create", "create_config", "update_config"):
        with pytest.raises(ValueError, match="Dictionary"):
            getattr(report, operation)("not a dictionary")
    with pytest.raises(ValueError, match="Dictionary"):
        report.search(filters="not a dictionary")
    assert len(transport.calls) == 1
