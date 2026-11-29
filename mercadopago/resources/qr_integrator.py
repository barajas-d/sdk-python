"""QR integrator configuration for in-store MercadoPago payments."""

from mercadopago.core import MPBase


class QRIntegrator(MPBase):
    """Read and configure the authenticated account's QR integrator."""

    def get(self, request_options=None):
        """Retrieve the integrator configuration.

        Returns the usual transport envelope whose ``response`` is a dict
        containing ``callback_url`` on a successful GET.
        """
        return self._get(uri="/instore/integrator", request_options=request_options)

    def update(self, integrator_object, request_options=None):
        """Create or update the QR integrator configuration with PATCH.

        Args:
            integrator_object: JSON object containing ``callback_url`` and
                optionally the deprecated ``notification_url``.
            request_options: Per-call authentication, headers, timeout and retries.

        Returns:
            dict: Unmodified transport envelope; a successful PATCH need not
            include a JSON response body.
        """
        if not isinstance(integrator_object, dict):
            raise ValueError("Param integrator_object must be a Dictionary")

        return self._patch(
            uri="/instore/integrator",
            data=integrator_object,
            request_options=request_options,
        )
