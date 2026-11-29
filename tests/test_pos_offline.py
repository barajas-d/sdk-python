"""Offline coverage for the POS resource and SDK facade."""
import json
from unittest.mock import Mock

import pytest

from mercadopago import SDK
from mercadopago.config import RequestOptions
from mercadopago.http import HttpClient
from mercadopago.resources import POS


@pytest.fixture
def transport():
    """Mock the HTTP boundary; no credentials or network are needed."""
    return Mock(spec=HttpClient)


@pytest.fixture
def sdk(transport):
    """Build an SDK with a local-only token and mocked transport."""
    return SDK("offline-token", http_client=transport)


def test_pos_factory_and_resource_export(sdk, transport):
    """The SDK exposes the canonical POS resource, distinct from Point."""
    resource = sdk.pos()
    assert isinstance(resource, POS)
    assert resource.request_options is sdk.request_options
    assert sdk.pos(RequestOptions(access_token="override-token")).request_options.access_token == (
        "override-token"
    )
    assert resource is not sdk.point()
    transport.assert_not_called()


def test_search_forwards_all_documented_query_filters(sdk, transport):
    """Search sends optional POS filters as query params, not JSON."""
    expected = {"status": 200, "response": {"paging": {}, "results": []}}
    transport.get.return_value = expected
    filters = {
        "external_id": "POS001",
        "external_store_id": "SUC001",
        "store_id": "1234567",
        "category": 1,
    }
    options = RequestOptions(access_token="override-token")

    result = sdk.pos().search(filters=filters, request_options=options)

    assert result is expected
    transport.get.assert_called_once()
    call = transport.get.call_args.kwargs
    assert call["url"] == "https://api.mercadopago.com/pos"
    assert call["params"] == filters
    assert call["headers"]["Authorization"] == "Bearer override-token"
    assert call["headers"]["Content-type"] == "application/json"
    assert call["timeout"] == options.connection_timeout
    assert call["maxretries"] == options.max_retries


def test_search_without_filters(sdk, transport):
    """Omitting filters leaves query parameters unset."""
    expected = {"status": 200, "response": {"paging": {}, "results": []}}
    transport.get.return_value = expected

    assert sdk.pos().search() is expected
    assert transport.get.call_args.kwargs["params"] is None
    assert transport.get.call_args.kwargs["url"].endswith("/pos")


def test_create_sends_json_pos_request(sdk, transport):
    """Create passes the POS request body and returns the raw transport result."""
    expected = {"status": 201, "response": {"id": 123}}
    transport.post.return_value = expected
    body = {
        "name": "Main POS",
        "store_id": "1234567",
        "external_id": "POS001",
        "external_store_id": "SUC001",
        "fixed_amount": False,
    }
    options = RequestOptions(access_token="override-token")

    result = sdk.pos().create(body, request_options=options)

    assert result is expected
    transport.post.assert_called_once()
    call = transport.post.call_args.kwargs
    assert call["url"] == "https://api.mercadopago.com/pos"
    assert json.loads(call["data"]) == body
    assert call["params"] is None
    assert call["headers"]["Authorization"] == "Bearer override-token"
    assert call["headers"]["Content-type"] == "application/json"
    assert call["timeout"] == options.connection_timeout
    assert call["maxretries"] == options.max_retries


@pytest.mark.parametrize("body", [None, "not a dict", [], {"name": "Missing store"},
                                  {"store_id": "1234567"}])
def test_create_requires_pos_request_with_name_and_store_id(sdk, transport, body):
    """Reject missing required fields before reaching the transport."""
    with pytest.raises(ValueError):
        sdk.pos().create(body)
    transport.post.assert_not_called()


def test_get_by_id_forwards_options_and_returns_transport_response(sdk, transport):
    expected = {"status": 200, "response": {"id": 123, "name": "Main POS"}}
    transport.get.return_value = expected
    options = RequestOptions(access_token="override-token")

    assert sdk.pos().get(123, request_options=options) is expected
    transport.get.assert_called_once()
    call = transport.get.call_args.kwargs
    assert call["url"] == "https://api.mercadopago.com/pos/123"
    assert call["params"] is None
    assert call["headers"]["Authorization"] == "Bearer override-token"
    assert call["timeout"] == options.connection_timeout
    assert call["maxretries"] == options.max_retries


def test_update_by_id_sends_json_body(sdk, transport):
    expected = {"status": 200, "response": {"id": 123, "name": "Updated POS"}}
    transport.put.return_value = expected
    body = {"name": "Updated POS", "store_id": "1234567"}
    options = RequestOptions(access_token="override-token")

    assert sdk.pos().update("123", body, request_options=options) is expected
    transport.put.assert_called_once()
    call = transport.put.call_args.kwargs
    assert call["url"] == "https://api.mercadopago.com/pos/123"
    assert json.loads(call["data"]) == body
    assert call["params"] is None
    assert call["headers"]["Authorization"] == "Bearer override-token"
    assert call["headers"]["Content-type"] == "application/json"
    assert call["timeout"] == options.connection_timeout
    assert call["maxretries"] == options.max_retries


def test_update_rejects_non_dict_body(sdk, transport):
    with pytest.raises(ValueError):
        sdk.pos().update(123, "not a dict")
    transport.put.assert_not_called()


def test_delete_by_id_forwards_options_and_returns_transport_response(sdk, transport):
    expected = {"status": 200, "response": None}
    transport.delete.return_value = expected
    options = RequestOptions(access_token="override-token")

    assert sdk.pos().delete(123, request_options=options) is expected
    transport.delete.assert_called_once()
    call = transport.delete.call_args.kwargs
    assert call["url"] == "https://api.mercadopago.com/pos/123"
    assert call["params"] is None
    assert call["headers"]["Authorization"] == "Bearer override-token"
    assert call["timeout"] == options.connection_timeout
    assert call["maxretries"] == options.max_retries
