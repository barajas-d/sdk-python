"""Offline transport contract tests for the POS and store resources."""

import json

import pytest

from mercadopago import SDK
from mercadopago.config import RequestOptions
from mercadopago.core import MPBase
from mercadopago.http import HttpClient
from mercadopago.resources import Customer, POS, Store
from mercadopago.resources.pos import POS as CanonicalPOS
from mercadopago.resources.store import Store as CanonicalStore


class RecordingHttpClient(HttpClient):
    """Record requests at the transport boundary without opening a session."""

    def __init__(self):
        self.calls = []
        self.result = {"status": 200, "response": {"id": "returned-id"}}

    def request(self, method, url, maxretries=None, **kwargs):
        self.calls.append({"method": method, "url": url,
                           "maxretries": maxretries, **kwargs})
        return self.result


@pytest.fixture
def client_and_sdk():
    client = RecordingHttpClient()
    return client, SDK("offline-token", http_client=client)


def test_facade_exposes_canonical_resources(client_and_sdk):
    client, sdk = client_and_sdk
    assert POS is CanonicalPOS
    assert Store is CanonicalStore
    assert issubclass(POS, MPBase)
    assert issubclass(Store, MPBase)
    assert issubclass(Customer, MPBase)
    assert isinstance(sdk.pos(), POS)
    assert isinstance(sdk.store(), Store)
    assert sdk.pos().request_options is sdk.request_options
    assert sdk.store().request_options is sdk.request_options
    assert sdk.pos()._MPBase__http_client is client
    assert sdk.store()._MPBase__http_client is client


def test_pos_list_all_uses_user_path_and_per_call_options(client_and_sdk):
    client, sdk = client_and_sdk
    options = RequestOptions(custom_headers={"x-test-request": "pos-list"})

    result = sdk.pos().list_all(27182, request_options=options)

    assert result is client.result
    assert len(client.calls) == 1
    call = client.calls[0]
    assert call["method"] == "GET"
    assert call["url"] == "https://api.mercadopago.com/users/27182/pos"
    assert call["params"] is None
    assert call["headers"]["Authorization"] == "Bearer offline-token"
    assert call["headers"]["x-test-request"] == "pos-list"
    assert call["timeout"] == options.connection_timeout
    assert call["maxretries"] == options.max_retries


@pytest.mark.parametrize(
    ("operation", "expected_method", "expected_path", "expected_params", "expected_body"),
    [
        (lambda store, options: store.create(42, {"name": "Counter", "external_id": "E-1"},
                                              request_options=options),
         "POST", "/users/42/stores", None, {"name": "Counter", "external_id": "E-1"}),
        (lambda store, options: store.search(42, {"external_id": "E-1"},
                                              request_options=options),
         "GET", "/users/42/stores/search", {"external_id": "E-1"}, None),
        (lambda store, options: store.delete(42, "store-A", request_options=options),
         "DELETE", "/users/42/stores/store-A", None, None),
        (lambda store, options: store.update(42, "store-A", {"name": "New name"},
                                              request_options=options),
         "PUT", "/users/42/stores/store-A", None, {"name": "New name"}),
    ],
)
def test_store_operations_use_correct_wire_roles(
    client_and_sdk, operation, expected_method, expected_path, expected_params, expected_body
):
    client, sdk = client_and_sdk
    options = RequestOptions(custom_headers={"x-test-request": "store"})

    result = operation(sdk.store(), options)

    assert result is client.result
    assert len(client.calls) == 1
    call = client.calls[0]
    assert call["method"] == expected_method
    assert call["url"] == "https://api.mercadopago.com" + expected_path
    assert call["params"] == expected_params
    if expected_body is None:
        assert "data" not in call or call["data"] is None
    else:
        assert json.loads(call["data"]) == expected_body
        assert call["headers"]["Content-type"] == "application/json"
    assert call["headers"]["Authorization"] == "Bearer offline-token"
    assert call["headers"]["x-test-request"] == "store"
    assert call["timeout"] == options.connection_timeout
    assert call["maxretries"] == options.max_retries


def test_store_search_omits_optional_external_id(client_and_sdk):
    client, sdk = client_and_sdk
    result = sdk.store().search("seller-B")

    assert result is client.result
    assert client.calls[0]["method"] == "GET"
    assert client.calls[0]["url"] == (
        "https://api.mercadopago.com/users/seller-B/stores/search"
    )
    assert client.calls[0]["params"] is None


@pytest.mark.parametrize("operation", ["create", "update"])
def test_store_writes_reject_non_dictionary_bodies(client_and_sdk, operation):
    client, sdk = client_and_sdk
    store = sdk.store()
    with pytest.raises(ValueError, match="store_object must be a Dictionary"):
        if operation == "create":
            store.create(42, "not a dictionary")
        else:
            store.update(42, "store-A", "not a dictionary")
    assert client.calls == []
