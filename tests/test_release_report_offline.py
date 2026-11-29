"""Offline transport coverage for the releases report resource."""
import json

import pytest

from mercadopago import SDK
from mercadopago.config import RequestOptions
from mercadopago.http import HttpClient
from mercadopago.resources import ReleaseReport
from mercadopago.core import MPBase


BASE_URL = "https://api.mercadopago.com/v1/account/release_report"


class RecordingHttpClient(HttpClient):
    """Record requests and provide fixed JSON envelopes, without network access."""

    def __init__(self):
        self.calls = []
        self.result = {"status": 200, "response": {"results": []}}

    def _record(self, method, **kwargs):
        self.calls.append((method, kwargs))
        return self.result

    def get(self, url, headers, params=None, timeout=None, maxretries=None):
        return self._record("GET", url=url, headers=headers, params=params,
                            timeout=timeout, maxretries=maxretries)

    def post(self, url, headers, data=None, params=None, timeout=None, maxretries=None):
        return self._record("POST", url=url, headers=headers, data=data,
                            params=params, timeout=timeout, maxretries=maxretries)

    def put(self, url, headers, data=None, params=None, timeout=None, maxretries=None):
        return self._record("PUT", url=url, headers=headers, data=data,
                            params=params, timeout=timeout, maxretries=maxretries)

    def delete(self, url, headers, params=None, timeout=None, maxretries=None):
        return self._record("DELETE", url=url, headers=headers, params=params,
                            timeout=timeout, maxretries=maxretries)


@pytest.fixture
def report_client():
    """Create an SDK using only an in-memory transport and a dummy token."""
    transport = RecordingHttpClient()
    sdk = SDK("offline-token", http_client=transport)
    return sdk, transport


def assert_request(transport, method, path, *, body=None, query=None):
    """Check method, route and strict separation of query and JSON body."""
    verb, call = transport.calls[-1]
    assert verb == method
    assert call["url"] == BASE_URL + path
    assert call["params"] == query
    if method in ("POST", "PUT"):
        assert (json.loads(call["data"]) if call["data"] is not None else None) == body
    else:
        assert "data" not in call
    assert call["headers"]["Authorization"] == "Bearer offline-token"
    assert call["timeout"] is not None


def test_public_factory_and_existing_entry_points(report_client):
    sdk, transport = report_client
    assert issubclass(ReleaseReport, MPBase)
    assert isinstance(sdk.release_report(), ReleaseReport)
    assert sdk.release_report().request_options is sdk.request_options
    assert sdk.release_report()._MPBase__http_client is transport
    for factory in (
        "advanced_payment", "qr_integrator", "card_token", "card", "customer",
        "disbursement_refund", "identification_type", "invoice", "oauth",
        "point", "pos", "store", "merchant_order", "order", "payment",
        "payment_methods", "preapproval", "preference", "refund", "user",
        "chargeback", "claim", "subscription", "plan", "terminal",
    ):
        assert callable(getattr(sdk, factory))
    override = RequestOptions(custom_headers={"X-Offline": "yes"})
    assert sdk.release_report(override).request_options is override
    sdk.release_report(override).get()
    assert transport.calls[-1][1]["headers"]["X-Offline"] == "yes"
    assert transport.calls[-1][1]["headers"]["Authorization"] == "Bearer offline-token"


def test_get_and_create_report(report_client):
    sdk, transport = report_client
    report = sdk.release_report()
    expected = {"status": 200, "response": {"results": [{"id": "report-1"}]}}
    transport.result = expected
    assert report.get() is expected
    assert_request(transport, "GET", "")

    request = {"begin_date": "2027-01-01T00:00:00Z",
               "end_date": "2027-01-31T23:59:59Z"}
    task = {"status": 202, "response": {"id": "task-1", "status": "pending"}}
    transport.result = task
    assert report.create(request) is task
    assert_request(transport, "POST", "", body=request)


def test_config_operations(report_client):
    sdk, transport = report_client
    report = sdk.release_report()
    config = {
        "columns": ["date", "description"],
        "file_name_prefix": "releases",
        "frequency": {"type": "daily"},
        "sftp_info": {"host": "sftp.example.com"},
        "separator": ";",
        "display_timezone": "America/Sao_Paulo",
        "notification_email_list": ["reports@example.com"],
    }
    expected = {"status": 200, "response": config}
    transport.result = expected
    assert report.get_config() is expected
    assert_request(transport, "GET", "/config")
    assert report.create_config(config) is expected
    assert_request(transport, "POST", "/config", body=config)
    assert report.update_config(config) is expected
    assert_request(transport, "PUT", "/config", body=config)


def test_list_and_schedule_operations(report_client):
    sdk, transport = report_client
    report = sdk.release_report()
    expected = {"status": 200, "response": {"results": []}}
    transport.result = expected
    assert report.list_scheduled() is expected
    assert_request(transport, "GET", "/list")
    transport.result = {"status": 200, "response": None}
    assert report.enable_schedule() is transport.result
    assert_request(transport, "POST", "/schedule", body=None)
    assert report.disable_schedule() is transport.result
    assert_request(transport, "DELETE", "/schedule")


def test_search_dates_are_query_and_task_id_is_path(report_client):
    sdk, transport = report_client
    report = sdk.release_report()
    dates = {"begin_date": "2027-01-01T00:00:00Z",
             "end_date": "2027-02-01T00:00:00Z"}
    expected = {"status": 200, "response": {"results": []}}
    transport.result = expected
    assert report.search(**dates) is expected
    assert_request(transport, "GET", "/search", query=dates)
    assert report.search() is expected
    assert_request(transport, "GET", "/search")
    task = {"status": 200, "response": {"id": "task-1", "status": "done"}}
    transport.result = task
    assert report.get_task("task-1") is task
    assert_request(transport, "GET", "/task/task-1")
