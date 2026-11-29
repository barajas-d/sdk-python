"""Payout batch operations for MercadoPago.

The payout endpoints are available in Argentina and Mexico (MLA, MLM).
Responses are returned in the transport's ``status``/``response`` shape;
the API does not declare a response media type for these operations.
"""

from mercadopago.core import MPBase


class Payout(MPBase):
    """Create payout batches and manage their transactions."""

    def create(self, payout_object, request_options=None):
        """Create a batch with ``transactions`` and ``external_reference``.

        Pass a JSON-compatible dictionary unchanged. Each transaction may
        contain ``amount``, ``beneficiary``, ``currency_id``, and
        ``payment_method_id``. Available in Argentina and Mexico (MLA, MLM).
        Returns the transport response without assuming a response schema.
        """
        if not isinstance(payout_object, dict):
            raise ValueError("Param payout_object must be a Dictionary")

        return self._post(
            uri="/v1/payouts",
            data=payout_object,
            request_options=request_options,
        )

    def list_transactions(self, payout_id, request_options=None):
        """List transactions for a payout batch by its identifier.

        Available in Argentina and Mexico (MLA, MLM). Returns the
        transport response without assuming a response schema.
        """
        return self._get(
            uri="/v1/payouts/" + str(payout_id) + "/transactions",
            request_options=request_options,
        )

    def cancel_transaction(self, payout_id, transaction_id, request_options=None):
        """Cancel a transaction belonging to a payout batch.

        Available in Argentina and Mexico (MLA, MLM). Returns the
        transport response without assuming a response schema.
        """
        return self._put(
            uri=("/v1/payouts/" + str(payout_id) + "/transactions/"
                 + str(transaction_id) + "/cancel"),
            request_options=request_options,
        )
