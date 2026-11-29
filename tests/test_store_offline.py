"""Offline coverage for the account Store lookup resource."""

import mercadopago
from mercadopago.config import RequestOptions
from mercadopago.core import MPBase
from mercadopago.http import HttpClient
from mercadopago.resources import Store


class FakeHttpClient(HttpClient):
    """Record GET requests and return a parsed store response without network I/O."""

    def __init__(self):
        self.get_calls = []

    def get(self, url, headers, params=None, timeout=None, maxretries=None):
        self.get_calls.append({
            "url": url,
            "headers": headers,
            "params": params,
            "timeout": timeout,
            "maxretries": maxretries,
        })
        return {"status": 200, "response": {"id": "store-123", "name": "Main store"}}


def test_store_get_uses_exact_path_and_returns_json_envelope():
    """The SDK exposes Store.get with the documented GET /stores/{id} path."""
    http_client = FakeHttpClient()
    sdk = mercadopago.SDK("offline-token", http_client=http_client)

    store = sdk.store()
    result = store.get("store-123")

    assert isinstance(store, Store)
    assert isinstance(store, MPBase)
    assert result == {"status": 200, "response": {"id": "store-123", "name": "Main store"}}
    assert len(http_client.get_calls) == 1
    request = http_client.get_calls[0]
    assert request["url"] == "https://api.mercadopago.com/stores/store-123"
    assert request["params"] is None
    assert request["headers"]["Authorization"] == "Bearer offline-token"
    assert request["headers"]["Content-type"] == "application/json"


def test_store_get_forwards_per_call_request_options():
    """A call-level override reaches MPBase's authenticated HTTP transport."""
    http_client = FakeHttpClient()
    sdk = mercadopago.SDK("offline-token", http_client=http_client)
    options = RequestOptions(custom_headers={"X-Store-Test": "offline"})

    result = sdk.store().get(42, request_options=options)

    assert result["status"] == 200
    request = http_client.get_calls[0]
    assert request["url"] == "https://api.mercadopago.com/stores/42"
    assert request["params"] is None
    assert request["headers"]["Authorization"] == "Bearer offline-token"
    assert request["headers"]["X-Store-Test"] == "offline"
    assert request["timeout"] == options.connection_timeout
    assert request["maxretries"] == options.max_retries


import json

import pytest


class RecordingStoreHttpClient(FakeHttpClient):
    """Capture all four store CRUD/search verbs without making HTTP requests."""

    def __init__(self):
        super().__init__()
        self.calls = []

    def get(self, url, headers, params=None, timeout=None, maxretries=None):
        self.calls.append(("GET", url, headers, params, None, timeout, maxretries))
        return {"status": 200, "response": {"results": [{"id": "store-123"}],
                                            "paging": {"total": 1}}}

    def post(self, url, headers, data=None, params=None, timeout=None, maxretries=None):
        self.calls.append(("POST", url, headers, params, data, timeout, maxretries))
        return {"status": 201, "response": {"id": "store-123"}}

    def put(self, url, headers, data=None, params=None, timeout=None, maxretries=None):
        self.calls.append(("PUT", url, headers, params, data, timeout, maxretries))
        return {"status": 200, "response": {"id": "store-123", "name": "Updated"}}

    def delete(self, url, headers, params=None, timeout=None, maxretries=None):
        self.calls.append(("DELETE", url, headers, params, None, timeout, maxretries))
        return {"status": 200, "response": None}


def test_store_create_passes_json_body_and_user_id_through_sdk():
    client = RecordingStoreHttpClient()
    sdk = mercadopago.SDK("offline-token", http_client=client)
    body = {"name": "Main", "external_id": "external-1",
            "business_hours": {"monday": [{"open": "09:00"}]},
            "location": {"street_name": "Example"}}
    options = RequestOptions(custom_headers={"X-Store-Test": "create"})

    result = sdk.store().create(42, body, request_options=options)

    assert result == {"status": 201, "response": {"id": "store-123"}}
    method, url, headers, params, data, timeout, retries = client.calls[0]
    assert method == "POST"
    assert url == "https://api.mercadopago.com/users/42/stores"
    assert params is None
    assert json.loads(data) == body
    assert headers["Authorization"] == "Bearer offline-token"
    assert headers["Content-type"] == "application/json"
    assert headers["X-Store-Test"] == "create"
    assert timeout == options.connection_timeout
    assert retries == options.max_retries


def test_store_search_places_optional_external_id_only_in_query():
    client = RecordingStoreHttpClient()
    sdk = mercadopago.SDK("offline-token", http_client=client)
    options = RequestOptions(custom_headers={"X-Store-Test": "search"})
    store = sdk.store(request_options=options)

    expected = {"status": 200, "response": {"results": [{"id": "store-123"}],
                                            "paging": {"total": 1}}}
    assert store.search(42) == expected
    assert store.search(42, external_id="external-1") == expected
    assert len(client.calls) == 2
    for call, query in zip(client.calls, (None, {"external_id": "external-1"})):
        method, url, headers, params, data, timeout, retries = call
        assert method == "GET"
        assert url == "https://api.mercadopago.com/users/42/stores/search"
        assert params == query
        assert data is None
        assert headers["Authorization"] == "Bearer offline-token"
        assert headers["X-Store-Test"] == "search"
        assert timeout == options.connection_timeout
        assert retries == options.max_retries


def test_store_update_and_delete_use_both_path_ids_and_correct_verbs():
    client = RecordingStoreHttpClient()
    sdk = mercadopago.SDK("offline-token", http_client=client)
    options = RequestOptions(custom_headers={"X-Store-Test": "mutate"})
    body = {"name": "Updated", "external_id": "external-2"}
    store = sdk.store()

    assert store.update(42, "store-123", body, request_options=options) == {
        "status": 200, "response": {"id": "store-123", "name": "Updated"}}
    assert store.delete(42, "store-123", request_options=options) == {
        "status": 200, "response": None}
    assert [call[0] for call in client.calls] == ["PUT", "DELETE"]
    for method, url, headers, params, data, timeout, retries in client.calls:
        assert url == "https://api.mercadopago.com/users/42/stores/store-123"
        assert params is None
        assert headers["Authorization"] == "Bearer offline-token"
        assert headers["X-Store-Test"] == "mutate"
        assert timeout == options.connection_timeout
        assert retries == options.max_retries
        if method == "PUT":
            assert headers["Content-type"] == "application/json"
            assert json.loads(data) == body
        else:
            assert data is None


@pytest.mark.parametrize("operation", ["create", "update"])
def test_store_write_methods_reject_non_dict_bodies(operation):
    client = RecordingStoreHttpClient()
    store = mercadopago.SDK("offline-token", http_client=client).store()
    with pytest.raises(ValueError, match="store_object must be a Dictionary"):
        if operation == "create":
            store.create(42, "not a dict")
        else:
            store.update(42, "store-123", "not a dict")
    assert client.calls == []
