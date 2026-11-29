"""Offline transport tests for Orders API search."""

import pytest

from mercadopago.config import RequestOptions
from mercadopago.core import MPBase
from mercadopago.http import HttpClient
from mercadopago.sdk import SDK


class RecordingHttpClient(HttpClient):
    """Return a fixed response while recording GET requests without network access."""

    def __init__(self, response):
        self.response = response
        self.calls = []

    def get(self, url, headers, params=None, timeout=None, maxretries=None):
        self.calls.append({
            "method": "GET",
            "url": url,
            "headers": headers,
            "params": params,
            "timeout": timeout,
            "maxretries": maxretries,
        })
        return self.response


def test_order_search_forwards_all_query_filters_and_request_options():
    """Dates and optional filters remain query parameters, not a request body."""
    envelope = {
        "status": 200,
        "response": {"data": [{"id": "ORD123"}], "paging": {"total": 1}},
    }
    transport = RecordingHttpClient(envelope)
    order = SDK("offline-default-token", http_client=transport).order()
    assert isinstance(order, MPBase)
    filters = {
        "begin_date": "2027-01-01T00:00:00Z",
        "end_date": "2027-01-31T23:59:59Z",
        "external_reference": "ref-123",
        "type": "online",
        "status": "processed",
        "limit": 10,
        "offset": 5,
    }
    options = RequestOptions(
        access_token="offline-override-token",
        connection_timeout=2.0,
        max_retries=0,
        custom_headers={"X-Test": "override"},
    )

    result = order.search(filters=filters, request_options=options)

    assert result is envelope
    assert len(transport.calls) == 1
    call = transport.calls[0]
    assert call["method"] == "GET"
    assert call["url"] == "https://api.mercadopago.com/v1/orders"
    assert call["params"] is filters
    assert call["headers"]["Authorization"] == "Bearer offline-override-token"
    assert call["headers"]["X-Test"] == "override"
    assert call["timeout"] == 2.0
    assert call["maxretries"] == 0


def test_order_search_accepts_omitted_filters_without_changing_response():
    """Leave optional arguments to MPBase and return the transport envelope."""
    envelope = {"status": 400, "response": {"message": "date range required"}}
    transport = RecordingHttpClient(envelope)
    order = SDK("offline-token", http_client=transport).order()

    assert order.search() is envelope
    assert transport.calls[0]["method"] == "GET"
    assert transport.calls[0]["url"] == "https://api.mercadopago.com/v1/orders"
    assert transport.calls[0]["params"] is None
    assert transport.calls[0]["headers"]["Authorization"] == "Bearer offline-token"


def test_order_search_reuses_mpbase_filter_type_check():
    """Reject non-dictionary filters before calling the transport."""
    transport = RecordingHttpClient({"status": 200, "response": {}})
    order = SDK("offline-token", http_client=transport).order()

    with pytest.raises(ValueError, match="Filters must be a Dictionary"):
        order.search(filters=["begin_date", "end_date"])
    assert transport.calls == []
