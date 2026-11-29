"""Store resource for retrieving a MercadoPago store by ID.

Wraps the ``GET /stores/{id}`` endpoint. Point device operations remain
available through the separate :class:`~mercadopago.resources.point.Point` resource.
"""
from mercadopago.core import MPBase


class Store(MPBase):
    """Provides read access to MercadoPago stores."""

    def get(self, store_id, request_options=None):
        """Retrieves a store by its ID.

        Args:
            store_id: Identifier of the store to retrieve.
            request_options: Per-call configuration overrides.

        Returns:
            dict: Transport result with ``status`` and decoded JSON ``response``.
        """
        return self._get(
            uri="/stores/" + str(store_id),
            request_options=request_options,
        )

    # GET /stores/{id} is implemented by get() above; keep it separate from
    # Point device retrieval and the user-scoped store operations below.
    def create(self, user_id, store_object, request_options=None):
        """Create a user's store with a JSON-compatible store dictionary.

        Returns the transport dictionary containing ``status`` and ``response``.
        """
        if not isinstance(store_object, dict):
            raise ValueError("Param store_object must be a Dictionary")

        return self._post(uri="/users/" + str(user_id) + "/stores",
                          data=store_object, request_options=request_options)

    def search(self, user_id, filters=None, request_options=None):
        """Search a user's stores; ``external_id`` is an optional query filter."""
        return self._get(uri="/users/" + str(user_id) + "/stores/search",
                         filters=filters, request_options=request_options)

    def delete(self, user_id, id, request_options=None):
        """Delete a user's store by its ID; return the transport dictionary."""
        return self._delete(uri="/users/" + str(user_id) + "/stores/" + str(id),
                            request_options=request_options)

    def update(self, user_id, id, store_object, request_options=None):
        """Update a user's store with a JSON-compatible dictionary."""
        if not isinstance(store_object, dict):
            raise ValueError("Param store_object must be a Dictionary")

        return self._put(uri="/users/" + str(user_id) + "/stores/" + str(id),
                         data=store_object, request_options=request_options)
