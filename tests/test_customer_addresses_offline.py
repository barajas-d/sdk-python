"""Offline transport tests for customer-scoped address operations."""

import json

import pytest

from mercadopago import SDK
from mercadopago.config import RequestOptions
from mercadopago.core import MPBase
from mercadopago.http import HttpClient
from mercadopago.resources.customer import Customer


class RecordingHttpClient(HttpClient):
    """Capture HTTP calls and supply responses without opening a connection."""

    def __init__(self):
        self.calls = []
        self.result = None

    def request(self, method, url, maxretries=None, **kwargs):
        self.calls.append((method, url, maxretries, kwargs))
        return self.result


@pytest.fixture
def customer_transport():
    """Build the public SDK customer resource using an offline transport."""
    transport = RecordingHttpClient()
    resource = SDK("offline-token", http_client=transport).customer()
    assert isinstance(resource, Customer)
    assert isinstance(resource, MPBase)
    return resource, transport


ADDRESS = {
    "zip_code": "01310-100",
    "street_name": "Av. Paulista",
    "street_number": "1000",
    "city": "São Paulo",
    "state": "SP",
    "country": "BR",
}
BASE = "https://api.mercadopago.com/v1/customers/customer-1/addresses"


@pytest.mark.parametrize(
    ("operation", "args", "method", "url", "body", "status", "payload"),
    [
        ("list_addresses", ("customer-1",), "GET", BASE, None, 200, [ADDRESS]),
        ("create_address", ("customer-1", ADDRESS), "POST", BASE, ADDRESS, 201,
         {"id": "address-2", **ADDRESS}),
        ("get_address", ("customer-1", "address-2"), "GET",
         BASE + "/address-2", None, 200, {"id": "address-2", **ADDRESS}),
        ("update_address", ("customer-1", "address-2", ADDRESS), "PUT",
         BASE + "/address-2", ADDRESS, 200, {"id": "address-2", **ADDRESS}),
        ("delete_address", ("customer-1", "address-2"), "DELETE",
         BASE + "/address-2", None, 200, None),
    ],
)
def test_customer_address_transport_and_response(
    customer_transport, operation, args, method, url, body, status, payload
):
    """Each operation uses its documented path, verb and unaltered JSON body."""
    customer, transport = customer_transport
    expected = {"status": status, "response": payload}
    transport.result = expected
    override = RequestOptions(custom_headers={"x-test-header": "override"})

    result = getattr(customer, operation)(*args, request_options=override)

    assert result is expected
    assert len(transport.calls) == 1
    actual_method, actual_url, _, kwargs = transport.calls[0]
    assert (actual_method, actual_url) == (method, url)
    assert kwargs["params"] is None
    assert kwargs["headers"]["Authorization"] == "Bearer offline-token"
    assert kwargs["headers"]["x-test-header"] == "override"
    if body is None:
        assert "data" not in kwargs
    else:
        assert json.loads(kwargs["data"]) == body
        assert kwargs["headers"]["Content-type"] == "application/json"


@pytest.mark.parametrize("operation,args", [
    ("create_address", ("customer-1", "not a dict")),
    ("update_address", ("customer-1", "address-2", [ADDRESS])),
])
def test_address_body_must_be_dict(customer_transport, operation, args):
    """Invalid address bodies fail before any transport call."""
    customer, transport = customer_transport
    with pytest.raises(ValueError, match="address_object must be a Dictionary"):
        getattr(customer, operation)(*args)
    assert transport.calls == []


@pytest.mark.parametrize("operation,args,method,url", [
    ("search", (), "GET", "https://api.mercadopago.com/v1/customers/search"),
    ("get", ("customer-1",), "GET", "https://api.mercadopago.com/v1/customers/customer-1"),
    ("create", ({"email": "buyer@example.com"},), "POST",
     "https://api.mercadopago.com/v1/customers"),
    ("update", ("customer-1", {"first_name": "Buyer"}), "PUT",
     "https://api.mercadopago.com/v1/customers/customer-1"),
    ("delete", ("customer-1",), "DELETE",
     "https://api.mercadopago.com/v1/customers/customer-1"),
])
def test_existing_customer_methods_remain_available(customer_transport, operation, args,
                                                    method, url):
    """Address methods do not displace existing customer operations."""
    customer, transport = customer_transport
    expected = {"status": 200, "response": {"id": "customer-1"}}
    transport.result = expected
    assert getattr(customer, operation)(*args) is expected
    assert transport.calls[0][:2] == (method, url)
