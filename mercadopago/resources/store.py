"""Store resource for MercadoPago account stores.

Provides lookup by store ID via ``GET /stores/{id}``. Stores are
independent of Point payment devices and POS QR locations.
"""
from mercadopago.core import MPBase


class Store(MPBase):
    """Retrieves stores associated with a MercadoPago account."""

    def get(self, store_id, request_options=None):
        """Retrieve a store by ID.

        Args:
            store_id: Identifier of the store to retrieve.
            request_options: Optional per-call configuration overrides.

        Returns:
            dict: HTTP response envelope containing the store JSON on success.
        """
        return self._get(
            uri="/stores/" + str(store_id),
            request_options=request_options,
        )

    def create(self, user_id, store_object, request_options=None):
        """Create a store for a user with a JSON dict body.

        ``store_object`` requires ``name`` and may include ``external_id``,
        ``business_hours``, and ``location``. Returns the transport envelope.
        """
        if not isinstance(store_object, dict):
            raise ValueError("Param store_object must be a Dictionary")

        return self._post(
            uri="/users/" + str(user_id) + "/stores",
            data=store_object,
            request_options=request_options,
        )

    def search(self, user_id, external_id=None, request_options=None):
        """Search a user's stores, optionally filtering by external store ID.

        Returns the HTTP envelope with JSON ``results`` and ``paging``.
        """
        filters = {"external_id": external_id} if external_id is not None else None
        return self._get(
            uri="/users/" + str(user_id) + "/stores/search",
            filters=filters,
            request_options=request_options,
        )

    def delete(self, user_id, store_id, request_options=None):
        """Delete a user's store by ID; return the transport result."""
        return self._delete(
            uri="/users/" + str(user_id) + "/stores/" + str(store_id),
            request_options=request_options,
        )

    def update(self, user_id, store_id, store_object, request_options=None):
        """Update a user's store using a JSON dict body requiring ``name``.

        Returns the transport envelope containing the updated store JSON.
        """
        if not isinstance(store_object, dict):
            raise ValueError("Param store_object must be a Dictionary")

        return self._put(
            uri="/users/" + str(user_id) + "/stores/" + str(store_id),
            data=store_object,
            request_options=request_options,
        )
