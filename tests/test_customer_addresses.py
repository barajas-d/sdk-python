"""Offline transport coverage for the Customer address endpoints."""

import json

import pytest

from mercadopago import SDK
from mercadopago.config import RequestOptions
from mercadopago.core import MPBase
from mercadopago.http import HttpClient
from mercadopago.resources.customer import Customer


class RecordingHttpClient(HttpClient):
    """Record HTTP requests rather than opening a session or using the network."""

    def __init__(self):
        self.calls = []
        self.result = None

    def request(self, method, url, maxretries=None, **kwargs):
        self.calls.append((method, url, maxretries, kwargs))
        return self.result


@pytest.fixture
def customer_and_transport():
    transport = RecordingHttpClient()
    customer = SDK("offline-token", http_client=transport).customer()
    assert isinstance(customer, Customer)
    assert isinstance(customer, MPBase)
    return customer, transport


ADDRESS = {
    "zip_code": "01310-100",
    "street_name": "Av. Paulista",
    "street_number": "1000",
    "city": "São Paulo",
    "state": "SP",
    "country": "BR",
}


@pytest.mark.parametrize(
    ("operation", "args", "verb", "path", "body", "result"),
    [
        (
            "list_addresses", ("cust-123",), "GET",
            "/v1/customers/cust-123/addresses", None,
            {"status": 200, "response": [dict(ADDRESS, id="addr-456")]},
        ),
        (
            "create_address", ("cust-123", ADDRESS), "POST",
            "/v1/customers/cust-123/addresses", ADDRESS,
            {"status": 201, "response": dict(ADDRESS, id="addr-456")},
        ),
        (
            "get_address", ("cust-123", "addr-456"), "GET",
            "/v1/customers/cust-123/addresses/addr-456", None,
            {"status": 200, "response": dict(ADDRESS, id="addr-456")},
        ),
        (
            "update_address", ("cust-123", "addr-456", ADDRESS), "PUT",
            "/v1/customers/cust-123/addresses/addr-456", ADDRESS,
            {"status": 200, "response": dict(ADDRESS, id="addr-456")},
        ),
        (
            "delete_address", ("cust-123", "addr-456"), "DELETE",
            "/v1/customers/cust-123/addresses/addr-456", None,
            {"status": 200, "response": None},
        ),
    ],
)
def test_customer_address_transport_and_envelope(
    customer_and_transport, operation, args, verb, path, body, result
):
    customer, transport = customer_and_transport
    transport.result = result

    assert getattr(customer, operation)(*args) is result
    assert len(transport.calls) == 1
    method, url, retries, kwargs = transport.calls[0]
    assert method == verb
    assert url == "https://api.mercadopago.com" + path
    assert retries == 3
    assert kwargs["timeout"] == 60.0
    assert kwargs["params"] is None
    assert kwargs["headers"]["Authorization"] == "Bearer offline-token"
    if verb != "DELETE":
        assert kwargs["headers"]["Content-type"] == "application/json"
    if body is None:
        assert "data" not in kwargs
    else:
        assert json.loads(kwargs["data"]) == body


@pytest.mark.parametrize(
    ("operation", "args"),
    [
        ("create_address", ("cust-123", "not a dictionary")),
        ("update_address", ("cust-123", "addr-456", ["not a dictionary"])),
    ],
)
def test_customer_address_bodies_must_be_dictionaries(
    customer_and_transport, operation, args
):
    customer, transport = customer_and_transport
    with pytest.raises(ValueError, match="address_object must be a Dictionary"):
        getattr(customer, operation)(*args)
    assert transport.calls == []


@pytest.mark.parametrize(
    ("operation", "args"),
    [
        ("list_addresses", (42,)),
        ("create_address", (42, ADDRESS)),
        ("get_address", (42, 7)),
        ("update_address", (42, 7, ADDRESS)),
        ("delete_address", (42, 7)),
    ],
)
def test_customer_address_methods_forward_request_options(
    customer_and_transport, operation, args
):
    customer, transport = customer_and_transport
    transport.result = {"status": 200, "response": None}
    options = RequestOptions(
        connection_timeout=4.0,
        max_retries=1,
        custom_headers={"x-idempotency-key": "offline-id"},
    )

    assert getattr(customer, operation)(*args, request_options=options) is transport.result
    method, url, retries, kwargs = transport.calls[0]
    assert url.endswith("/v1/customers/42/addresses" + (
        "/7" if operation in ("get_address", "update_address", "delete_address") else ""
    ))
    assert method in ("GET", "POST", "PUT", "DELETE")
    assert retries == 1
    assert kwargs["timeout"] == 4.0
    assert kwargs["headers"]["Authorization"] == "Bearer offline-token"
    assert kwargs["headers"]["x-idempotency-key"] == "offline-id"
    assert kwargs["params"] is None
    assert options.access_token == "offline-token"
