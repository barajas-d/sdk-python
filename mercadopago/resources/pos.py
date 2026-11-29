"""Point-of-sale resource for MercadoPago's /pos API.

POS records belong to a store and provide a QR code for in-person payments.
This resource is distinct from Point device payment intents.
"""
from mercadopago.core import MPBase


class POS(MPBase):
    """Searches and creates store points of sale."""

    def list_all(self, user_id, request_options=None):
        """List a user's points of sale; return the transport response dictionary."""
        return self._get(uri="/users/" + str(user_id) + "/pos",
                         request_options=request_options)

    def search(self, filters=None, request_options=None):
        """Search POS records using optional query filters.

        ``filters`` may contain ``external_id``, ``external_store_id``,
        ``store_id``, and ``category``. Returns the transport response
        dictionary, including its HTTP status and parsed response.
        """
        return self._get(uri="/pos", filters=filters,
                         request_options=request_options)

    def create(self, pos_object, request_options=None):
        """Create a POS with a JSON body containing ``name`` and ``store_id``.

        Other supported body fields include ``external_id``,
        ``external_store_id``, ``category``, ``fixed_amount``, and ``url``.
        Returns the transport response dictionary unchanged.
        """
        if not isinstance(pos_object, dict):
            raise ValueError("Param pos_object must be a Dictionary")
        if "name" not in pos_object or "store_id" not in pos_object:
            raise ValueError("Param pos_object requires name and store_id")

        return self._post(uri="/pos", data=pos_object,
                          request_options=request_options)

    def get(self, pos_id, request_options=None):
        """Get a point of sale by ID; return the transport response dictionary."""
        return self._get(uri="/pos/" + str(pos_id), request_options=request_options)

    def update(self, pos_id, pos_object, request_options=None):
        """Update a point of sale with a JSON body; return the transport response."""
        if not isinstance(pos_object, dict):
            raise ValueError("Param pos_object must be a Dictionary")
        return self._put(uri="/pos/" + str(pos_id), data=pos_object,
                         request_options=request_options)

    def delete(self, pos_id, request_options=None):
        """Delete a point of sale by ID; return the transport response dictionary."""
        return self._delete(uri="/pos/" + str(pos_id), request_options=request_options)
