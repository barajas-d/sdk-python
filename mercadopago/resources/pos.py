"""Point-of-sale (POS) resource for the MercadoPago QR API.

POS locations and their QR codes are distinct from Point payment devices.
"""

from mercadopago.core import MPBase


class POS(MPBase):
    """Search and create points of sale within a store."""

    def search(self, filters=None, request_options=None):
        """Search POS using optional query filters.

        ``filters`` may include ``external_id``, ``external_store_id``,
        ``store_id``, and ``category``. Returns the unmodified HTTP response
        envelope with ``paging`` and ``results`` on success.
        """
        return self._get(uri="/pos", filters=filters,
                         request_options=request_options)

    def list_by_user(self, user_id, request_options=None):
        """List a user's POS devices; return the HTTP response envelope unchanged.

        The endpoint does not declare a response schema, so callers receive
        the response as returned by the HTTP client.
        """
        return self._get(uri="/users/" + str(user_id) + "/pos",
                         request_options=request_options)

    def list_all(self, user_id, request_options=None):
        """List a user's POS devices; return the HTTP response envelope unchanged.

        The endpoint does not declare a response schema, so callers receive
        the response as returned by the HTTP client.
        """
        return self._get(uri="/users/" + str(user_id) + "/pos",
                         request_options=request_options)

    def create(self, pos_object, request_options=None):
        """Create a POS with a JSON request body.

        ``pos_object`` requires ``name`` and ``store_id`` and can include
        ``external_id``, ``external_store_id``, ``category``, ``fixed_amount``,
        and ``url``. Returns the unmodified HTTP response envelope containing
        the created POS with its ID and QR fields on success.
        """
        if not isinstance(pos_object, dict):
            raise ValueError("Param pos_object must be a Dictionary")

        return self._post(uri="/pos", data=pos_object,
                          request_options=request_options)

    def get(self, pos_id, request_options=None):
        """Retrieve a point of sale by ID; return the HTTP response envelope."""
        return self._get(uri="/pos/" + str(pos_id),
                         request_options=request_options)

    def update(self, pos_id, pos_object, request_options=None):
        """Update a POS with a pass-through POSRequest JSON dictionary.

        Fields include ``name``, ``store_id``, ``external_id``,
        ``external_store_id``, ``category``, ``fixed_amount`` and ``url``.
        Returns the HTTP response envelope unchanged.
        """
        if not isinstance(pos_object, dict):
            raise ValueError("Param pos_object must be a Dictionary")

        return self._put(uri="/pos/" + str(pos_id), data=pos_object,
                         request_options=request_options)

    def delete(self, pos_id, request_options=None):
        """Delete a POS by ID; return the HTTP response envelope unchanged."""
        return self._delete(uri="/pos/" + str(pos_id),
                            request_options=request_options)
