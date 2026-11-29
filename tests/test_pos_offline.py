"""Offline transport contracts for POS search and creation."""

import json
from urllib.parse import parse_qs, urlsplit

import pytest

from mercadopago import SDK
from mercadopago.config import RequestOptions
from mercadopago.http import HttpClient
from mercadopago.resources import POS, Point


class RecordingHttpClient(HttpClient):
    """Capture the verb and wire arguments without opening a session."""

    def __init__(self, response):
        self.calls = []
        self.response = response

    def request(self, method, url, maxretries=None, **kwargs):
        self.calls.append({"method": method, "url": url,
                           "maxretries": maxretries, **kwargs})
        return self.response


def make_sdk(response, request_options=None):
    """Build a client with a fake transport and a non-live token."""
    transport = RecordingHttpClient(response)
    return SDK("OFFLINE_TOKEN", http_client=transport,
               request_options=request_options), transport


@pytest.mark.parametrize("filters", [
    {"external_id": "POS 001", "external_store_id": "SUC/001",
     "store_id": "1234567", "category": 3},
    None,
])
def test_pos_search_sends_get_query_and_returns_unmodified_response(filters):
    payload = {"paging": {"total": 1, "offset": 0, "limit": 50},
               "results": [{"id": 12, "name": "Main POS"}]}
    expected = {"status": 200, "response": payload}
    sdk, transport = make_sdk(expected)

    resource = sdk.pos()
    assert isinstance(resource, POS)
    assert resource.search(filters=filters) is expected

    call, = transport.calls
    assert call["method"] == "GET"
    assert call["url"] == "https://api.mercadopago.com/pos"
    assert urlsplit(call["url"]).query == ""
    assert call["params"] == filters
    # HttpClient forwards params to requests; check the resulting query encoding.
    from requests import Request
    prepared = Request("GET", call["url"], params=call["params"]).prepare()
    query = parse_qs(urlsplit(prepared.url).query)
    assert query == ({key: [str(value)] for key, value in filters.items()}
                     if filters is not None else {})
    assert "data" not in call
    assert call["headers"]["Authorization"] == "Bearer OFFLINE_TOKEN"
    assert call["headers"]["Content-type"] == "application/json"


@pytest.mark.parametrize("body", [
    {"name": "Main POS", "store_id": "1234567"},
    {"name": "Main POS", "store_id": "1234567", "external_id": "POS001",
     "external_store_id": "SUC001", "category": 3, "fixed_amount": False,
     "url": "https://example.com/checkout"},
])
def test_pos_create_posts_json_and_returns_unmodified_response(body):
    created = {"id": 12, "name": body["name"], "qr": {"image": "qr-data"}}
    expected = {"status": 201, "response": created}
    sdk, transport = make_sdk(expected)

    assert sdk.pos().create(body) is expected

    call, = transport.calls
    assert call["method"] == "POST"
    assert call["url"] == "https://api.mercadopago.com/pos"
    assert call["params"] is None
    assert isinstance(call["data"], str)
    assert json.loads(call["data"]) == body
    assert call["headers"]["Content-type"] == "application/json"
    assert call["headers"]["Authorization"] == "Bearer OFFLINE_TOKEN"


def test_pos_respects_factory_and_per_call_request_options():
    expected = {"status": 200, "response": {"paging": {}, "results": []}}
    sdk, transport = make_sdk(expected)
    factory_options = RequestOptions(connection_timeout=12.0, max_retries=2,
                                     custom_headers={"x-test": "factory"})
    call_options = RequestOptions(connection_timeout=4.0, max_retries=0,
                                  custom_headers={"x-test": "call"})
    pos = sdk.pos(request_options=factory_options)

    assert pos.search({"store_id": "123"}) is expected
    assert pos.search(request_options=call_options) is expected

    first, second = transport.calls
    assert first["params"] == {"store_id": "123"}
    assert first["headers"]["x-test"] == "factory"
    assert first["timeout"] == 12.0
    assert first["maxretries"] == 2
    assert second["params"] is None
    assert second["headers"]["x-test"] == "call"
    assert second["headers"]["Authorization"] == "Bearer OFFLINE_TOKEN"
    assert second["timeout"] == 4.0
    assert second["maxretries"] == 0

    assert pos.create({"name": "Counter", "store_id": "123"},
                      request_options=call_options) is expected
    post = transport.calls[-1]
    assert post["method"] == "POST"
    assert post["headers"]["x-test"] == "call"
    assert post["timeout"] == 4.0
    assert post["maxretries"] == 0


def test_pos_rejects_non_dict_body_and_filters_without_transport_calls():
    sdk, transport = make_sdk({"status": 200, "response": {}})
    with pytest.raises(ValueError, match="pos_object must be a Dictionary"):
        sdk.pos().create("not a dict")
    with pytest.raises(ValueError, match="Filters must be a Dictionary"):
        sdk.pos().search(filters="not a dict")
    assert transport.calls == []


def test_point_device_operations_remain_separate_from_pos():
    expected = {"status": 200, "response": {"devices": []}}
    sdk, transport = make_sdk(expected)
    point = sdk.point()
    assert isinstance(point, Point)
    assert not isinstance(point, POS)

    assert point.get_devices({"store_id": "123"}) is expected
    assert point.create("device-1", {"amount": 10}) is expected

    get_call, post_call = transport.calls
    assert get_call["method"] == "GET"
    assert get_call["url"] == "https://api.mercadopago.com/point/integration-api/devices"
    assert get_call["params"] == {"store_id": "123"}
    assert post_call["method"] == "POST"
    assert post_call["url"] == (
        "https://api.mercadopago.com/point/integration-api/devices/"
        "device-1/payment-intents"
    )
    assert json.loads(post_call["data"]) == {"amount": 10}


def test_pos_get_by_id_uses_get_and_returns_response_envelope():
    expected = {"status": 200, "response": {"id": 12, "name": "Main POS"}}
    sdk, transport = make_sdk(expected)

    assert isinstance(sdk.pos(), POS)
    assert sdk.pos().get(12) is expected

    call, = transport.calls
    assert call["method"] == "GET"
    assert call["url"] == "https://api.mercadopago.com/pos/12"
    assert call["params"] is None
    assert "data" not in call
    assert call["headers"]["Authorization"] == "Bearer OFFLINE_TOKEN"
    assert call["headers"]["Content-type"] == "application/json"


def test_pos_update_by_id_sends_entire_pos_request_and_returns_response():
    body = {"name": "Updated POS", "store_id": "1234567",
            "external_id": "POS001", "external_store_id": "SUC001",
            "category": 3, "fixed_amount": False,
            "url": "https://example.com/checkout"}
    expected = {"status": 200, "response": {"id": 12, **body}}
    sdk, transport = make_sdk(expected)

    assert sdk.pos().update("12", body) is expected

    call, = transport.calls
    assert call["method"] == "PUT"
    assert call["url"] == "https://api.mercadopago.com/pos/12"
    assert call["params"] is None
    assert json.loads(call["data"]) == body
    assert call["headers"]["Authorization"] == "Bearer OFFLINE_TOKEN"
    assert call["headers"]["Content-type"] == "application/json"


def test_pos_delete_by_id_uses_delete_and_returns_response_envelope():
    expected = {"status": 200, "response": None}
    sdk, transport = make_sdk(expected)

    assert sdk.pos().delete(12) is expected

    call, = transport.calls
    assert call["method"] == "DELETE"
    assert call["url"] == "https://api.mercadopago.com/pos/12"
    assert call["params"] is None
    assert "data" not in call
    assert call["headers"]["Authorization"] == "Bearer OFFLINE_TOKEN"


@pytest.mark.parametrize("operation", ["get", "update", "delete"])
def test_pos_identifier_operations_forward_per_call_options(operation):
    expected = {"status": 200, "response": {"id": 12}}
    sdk, transport = make_sdk(expected)
    factory_options = RequestOptions(connection_timeout=12.0, max_retries=2,
                                     custom_headers={"x-test": "factory"})
    call_options = RequestOptions(connection_timeout=4.0, max_retries=0,
                                  custom_headers={"x-test": "call"})
    pos = sdk.pos(request_options=factory_options)

    if operation == "update":
        assert pos.update(12, {"name": "Counter"}) is expected
        assert pos.update(12, {"name": "Counter"},
                          request_options=call_options) is expected
    else:
        method = getattr(pos, operation)
        assert method(12) is expected
        assert method(12, request_options=call_options) is expected

    first, second = transport.calls
    assert first["url"] == second["url"] == "https://api.mercadopago.com/pos/12"
    assert first["headers"]["x-test"] == "factory"
    assert first["timeout"] == 12.0
    assert first["maxretries"] == 2
    assert second["headers"]["x-test"] == "call"
    assert second["headers"]["Authorization"] == "Bearer OFFLINE_TOKEN"
    assert second["timeout"] == 4.0
    assert second["maxretries"] == 0


def test_pos_update_rejects_non_dictionary_without_transport_call():
    sdk, transport = make_sdk({"status": 200, "response": {}})
    with pytest.raises(ValueError, match="pos_object must be a Dictionary"):
        sdk.pos().update(12, "not a dict")
    assert transport.calls == []


def test_pos_lists_user_devices_without_assuming_response_schema():
    expected = {"status": 200, "response": [12, {"unexpected": "shape"}]}
    sdk, transport = make_sdk(expected)

    assert isinstance(sdk.pos(), POS)
    assert sdk.pos().list_by_user(12345) is expected

    call, = transport.calls
    assert call["method"] == "GET"
    assert call["url"] == "https://api.mercadopago.com/users/12345/pos"
    assert call["params"] is None
    assert "data" not in call
    assert call["headers"]["Authorization"] == "Bearer OFFLINE_TOKEN"
    assert call["headers"]["Content-type"] == "application/json"


def test_pos_user_listing_respects_factory_and_per_call_options():
    expected = {"status": 200, "response": None}
    sdk, transport = make_sdk(expected)
    factory_options = RequestOptions(connection_timeout=12.0, max_retries=2,
                                     custom_headers={"x-test": "factory"})
    call_options = RequestOptions(connection_timeout=4.0, max_retries=0,
                                  custom_headers={"x-test": "call"})
    pos = sdk.pos(request_options=factory_options)

    assert pos.list_by_user("12345") is expected
    assert pos.list_by_user("12345", request_options=call_options) is expected

    first, second = transport.calls
    assert first["url"] == second["url"] == (
        "https://api.mercadopago.com/users/12345/pos")
    assert first["method"] == second["method"] == "GET"
    assert first["params"] is second["params"] is None
    assert "data" not in first and "data" not in second
    assert first["headers"]["x-test"] == "factory"
    assert first["timeout"] == 12.0
    assert first["maxretries"] == 2
    assert second["headers"]["x-test"] == "call"
    assert second["headers"]["Authorization"] == "Bearer OFFLINE_TOKEN"
    assert second["timeout"] == 4.0
    assert second["maxretries"] == 0


def test_pos_list_all_user_scoped_get_preserves_response_and_options():
    expected = {"status": 200, "response": [12, {"unexpected": "shape"}]}
    sdk, transport = make_sdk(expected)
    factory_options = RequestOptions(connection_timeout=12.0, max_retries=2,
                                     custom_headers={"x-test": "factory"})
    call_options = RequestOptions(connection_timeout=4.0, max_retries=0,
                                  custom_headers={"x-test": "call"})
    pos = sdk.pos(request_options=factory_options)

    assert isinstance(pos, POS)
    assert pos.list_all(12345) is expected
    assert pos.list_all(12345, request_options=call_options) is expected

    first, second = transport.calls
    for call in (first, second):
        assert call["method"] == "GET"
        assert call["url"] == "https://api.mercadopago.com/users/12345/pos"
        assert call["params"] is None
        assert "data" not in call
        assert call["headers"]["Authorization"] == "Bearer OFFLINE_TOKEN"
        assert call["headers"]["Content-type"] == "application/json"
    assert first["headers"]["x-test"] == "factory"
    assert first["timeout"] == 12.0
    assert first["maxretries"] == 2
    assert second["headers"]["x-test"] == "call"
    assert second["timeout"] == 4.0
    assert second["maxretries"] == 0
