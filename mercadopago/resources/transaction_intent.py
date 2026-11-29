"""Transaction intents for Brazil (MLB) disbursements.

Provides the Pix and bank-transfer transaction-intent process and lookup
endpoints. Request bodies are passed through without reshaping their fields.
"""

from mercadopago.core import MPBase


class TransactionIntent(MPBase):
    """Process and retrieve Brazil transaction intents."""

    def process(self, transaction_intent_object, request_options=None):
        """Process a transaction intent using a JSON-compatible dict.

        The body may include ``external_reference``, ``point_of_interaction``
        and ``transaction``. Its fields are sent without alteration.

        Args:
            transaction_intent_object: Dict containing the request body.
            request_options: Optional per-call configuration overrides.

        Returns:
            dict: Transport response containing ``status`` and ``response``.

        Raises:
            ValueError: If the request body is not a dict.
        """
        if not isinstance(transaction_intent_object, dict):
            raise ValueError("Param transaction_intent_object must be a Dictionary")

        return self._post(
            uri="/v1/transaction-intents/process",
            data=transaction_intent_object,
            request_options=request_options,
        )

    def get(self, transaction_intent_id, request_options=None):
        """Get a transaction intent by its path ID.

        Args:
            transaction_intent_id: Identifier of the transaction intent.
            request_options: Optional per-call configuration overrides.

        Returns:
            dict: Transport response containing ``status`` and ``response``.
        """
        return self._get(
            uri="/v1/transaction-intents/" + str(transaction_intent_id),
            request_options=request_options,
        )
