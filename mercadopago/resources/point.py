"""Point resource for the MercadoPago Point Integration API.

Wraps ``/point/integration-api`` endpoints for in-person payment
processing through MercadoPago Point devices (card readers).

Supported operations: list devices, create payment intent, get payment
intent, and cancel payment intent.

Note: The ``change_operating_mode`` operation (PATCH
``/point/integration-api/devices/{device_id}``) is not included because
the Python SDK HTTP client does not currently expose a PATCH method.

`API reference
<https://www.mercadopago.com/developers/en/reference/in-person-payments/point/orders/create-order/post>`_
"""
from mercadopago.core import MPBase


class Point(MPBase):
    """Manages payment intents on MercadoPago Point (POS) devices.

    Enables in-person payment processing by creating payment intents
    that are sent to a physical Point device for the buyer to complete
    the transaction by inserting or tapping their card.

    Refund intents are created on a device, cancelled on that device,
    and retrieved by their refund intent identifier.

    Terminal actions support creating print jobs, reading their status,
    and cancelling pending jobs; terminals can also be listed separately
    from the devices returned by the Point integration API.
    """

    def get_devices(self, filters=None, request_options=None):
        """Lists Point devices linked to the authenticated account.

        Args:
            filters: Optional query-string parameters such as
                ``store_id`` and ``pos_id``.
            request_options: Per-call configuration overrides.

        Returns:
            dict: List of devices with their identifiers, operating
                modes, and statuses.

        Reference: https://www.mercadopago.com/developers/en/reference/in-person-payments/point/devices/list-devices/get
        """
        return self._get(
            uri="/point/integration-api/devices",
            filters=filters,
            request_options=request_options,
        )

    def create(self, device_id, payment_intent_object, request_options=None):
        """Creates a payment intent on a specific Point device.

        The payment intent is sent to the physical device, where the
        buyer completes the transaction.

        Args:
            device_id: Unique identifier of the target Point device.
            payment_intent_object: Dict describing the payment intent,
                including ``amount``, ``description``, and ``payment``
                method details.
            request_options: Per-call configuration overrides.

        Raises:
            ValueError: If *payment_intent_object* is not a ``dict``.

        Returns:
            dict: Created payment intent including its ``id`` and
                ``state``.

        Reference: https://www.mercadopago.com/developers/en/reference/in-person-payments/point/orders/create-order/post
        """
        if not isinstance(payment_intent_object, dict):
            raise ValueError("Param payment_intent_object must be a Dictionary")

        return self._post(
            uri="/point/integration-api/devices/" + str(device_id) + "/payment-intents",
            data=payment_intent_object,
            request_options=request_options,
        )

    def get(self, payment_intent_id, request_options=None):
        """Retrieves the current state of a payment intent by its ID.

        Use this to check whether the buyer has completed, cancelled,
        or is still processing the payment on the device.

        Args:
            payment_intent_id: Unique identifier of the payment intent.
            request_options: Per-call configuration overrides.

        Returns:
            dict: Payment intent details including its ``state`` and,
                when completed, the associated ``payment_id``.

        Reference: https://www.mercadopago.com/developers/en/reference/in-person-payments/point/orders/get-order/get
        """
        return self._get(
            uri="/point/integration-api/payment-intents/" + str(payment_intent_id),
            request_options=request_options,
        )

    def cancel(self, device_id, payment_intent_id, request_options=None):
        """Cancels a pending payment intent on a specific device.

        Use this to abort a transaction before the buyer completes the
        payment on the device.

        Args:
            device_id: Unique identifier of the Point device holding
                the intent.
            payment_intent_id: Unique identifier of the payment intent
                to cancel.
            request_options: Per-call configuration overrides.

        Returns:
            dict: Cancellation confirmation.

        Reference: https://www.mercadopago.com/developers/en/reference/in-person-payments/point/orders/cancel-order/post
        """
        return self._delete(
            uri="/point/integration-api/devices/" + str(device_id)
                + "/payment-intents/" + str(payment_intent_id),
            request_options=request_options,
        )

    def create_refund_intent(self, device_id, payment_id, amount=None, request_options=None):
        """Starts a refund intent on a Point device for a payment.

        Args:
            device_id: Identifier of the target device.
            payment_id: Identifier of the payment to refund.
            amount: Optional numeric refund amount; omit for a full refund.
            request_options: Per-call configuration overrides.

        Returns:
            dict: HTTP response envelope with the created refund intent.
        """
        data = {"payment_id": payment_id}
        if amount is not None:
            data["amount"] = amount
        return self._post(
            uri="/point/integration-api/devices/" + str(device_id) + "/refund",
            data=data,
            request_options=request_options,
        )

    def cancel_refund_intent(self, device_id, refund_intent_id, request_options=None):
        """Cancels a refund intent on its Point device.

        Args:
            device_id: Identifier of the target device.
            refund_intent_id: Identifier of the refund intent to cancel.
            request_options: Per-call configuration overrides.

        Returns:
            dict: HTTP response envelope; no JSON body is specified for 200.
        """
        return self._delete(
            uri="/point/integration-api/devices/" + str(device_id)
                + "/refund/" + str(refund_intent_id),
            request_options=request_options,
        )

    def get_refund_intent(self, refund_intent_id, request_options=None):
        """Retrieves a refund intent by ID, independent of the device.

        Args:
            refund_intent_id: Identifier of the refund intent.
            request_options: Per-call configuration overrides.

        Returns:
            dict: HTTP response envelope containing id, status, payment_id,
                and amount on success.
        """
        return self._get(
            uri="/point/integration-api/refund/" + str(refund_intent_id),
            request_options=request_options,
        )

    def create_terminal_action(self, action_object, request_options=None):
        """Send a print action to a terminal.

        ``action_object`` contains ``type`` (PRINT_INFO or PRINT_DTE),
        ``external_reference``, ``config`` and ``content``. The latter two
        objects are forwarded unchanged to the API.

        Returns the standard HTTP response envelope.
        """
        if not isinstance(action_object, dict):
            raise ValueError("Param action_object must be a Dictionary")

        return self._post(
            uri="/terminals/v1/actions",
            data=action_object,
            request_options=request_options,
        )

    def get_terminal_action(self, action_id, request_options=None):
        """Retrieve the status of a terminal action by ID."""
        return self._get(
            uri="/terminals/v1/actions/" + str(action_id),
            request_options=request_options,
        )

    def cancel_terminal_action(self, action_id, request_options=None):
        """Cancel a pending terminal action by ID."""
        return self._post(
            uri="/terminals/v1/actions/" + str(action_id) + "/cancel",
            request_options=request_options,
        )

    def list_terminals(self, request_options=None):
        """List Point terminals registered to the account."""
        return self._get(
            uri="/terminals/v1/list",
            request_options=request_options,
        )
