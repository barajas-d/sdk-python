"""Terminal setup resource for MercadoPago Point devices."""

from mercadopago.core import MPBase


class Terminal(MPBase):
    """Manage operating modes of registered terminals."""

    def update_operation_mode(self, terminals, request_options=None):
        """Set the operating mode of one or more terminals.

        Args:
            terminals: List of terminal objects, each containing a string
                ``id`` and ``operating_mode`` (``PDV`` or ``STANDALONE``).
            request_options: Optional per-call authentication and transport
                settings.

        Returns:
            dict: The HTTP client's response envelope. A successful 200
                response has no declared response body.
        """
        if not isinstance(terminals, list):
            raise ValueError("Param terminals must be a List")

        return self._patch(
            uri="/terminals/v1/setup",
            data={"terminals": terminals},
            request_options=request_options,
        )
