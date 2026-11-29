"""Payout batches and Brazilian transaction intents for MercadoPago.

Argentina and Mexico use payout batches; Brazil uses transaction intents.
All methods return the HTTP transport response envelope unchanged.
"""

from mercadopago.core import MPBase


class Payout(MPBase):
    """Manage payout batches and transaction-intent disbursements."""

    def create(self, payout_object, request_options=None):
        """Create a payout batch (Argentina and Mexico).

        ``payout_object`` contains ``external_reference`` and ``transactions``;
        each transaction may include ``amount``, ``beneficiary``,
        ``currency_id`` and ``payment_method_id``.
        """
        if not isinstance(payout_object, dict):
            raise ValueError("Param payout_object must be a Dictionary")
        return self._post(
            uri="/v1/payouts", data=payout_object,
            request_options=request_options,
        )

    def create_payout(self, payout_object, request_options=None):
        """Create a payout batch; alias for :meth:`create`."""
        return self.create(payout_object, request_options=request_options)

    def list_transactions(self, payout_id, request_options=None):
        """List the transactions belonging to a payout batch."""
        return self._get(
            uri=f"/v1/payouts/{payout_id}/transactions",
            request_options=request_options,
        )

    def cancel_transaction(self, payout_id, transaction_id, request_options=None):
        """Cancel one transaction in a payout batch (no request body)."""
        return self._put(
            uri=f"/v1/payouts/{payout_id}/transactions/{transaction_id}/cancel",
            request_options=request_options,
        )

    def process_transaction_intent(self, intent_object, request_options=None):
        """Process a Brazilian disbursement transaction intent.

        ``intent_object`` contains ``external_reference``,
        ``point_of_interaction`` and ``transaction``.
        """
        if not isinstance(intent_object, dict):
            raise ValueError("Param intent_object must be a Dictionary")
        return self._post(
            uri="/v1/transaction-intents/process", data=intent_object,
            request_options=request_options,
        )

    def get_transaction_intent(self, intent_id, request_options=None):
        """Retrieve the status of a Brazilian transaction intent by ID."""
        return self._get(
            uri=f"/v1/transaction-intents/{intent_id}",
            request_options=request_options,
        )
