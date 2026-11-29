"""QR integrator configuration for in-store payments."""
from json.encoder import JSONEncoder

from mercadopago.config import RequestOptions
from mercadopago.core import MPBase


class QRIntegrator(MPBase):
    """Read or configure the authenticated account's QR callback URL.

    Both operations return the standard transport response dictionary with
    ``status`` and ``response`` keys.
    """

    def __init__(self, request_options, http_client):
        super().__init__(request_options, http_client)
        self._http_client = http_client

    def get(self, request_options=None):
        """Retrieve the integrator configuration (including ``callback_url``).

        Args:
            request_options: Optional per-call authentication and transport options.
        """
        return self._get(uri="/instore/integrator", request_options=request_options)

    def update(self, callback_url=None, request_options=None, notification_url=None):
        """Create or update QR integrator configuration using PATCH.

        Args:
            callback_url: URL to receive QR payment events, or a configuration dict.
            request_options: Optional per-call authentication and transport options.
            notification_url: Deprecated notification URL accepted by the API.
        """
        if isinstance(callback_url, dict):
            data = callback_url.copy()
            if notification_url is not None:
                data["notification_url"] = notification_url
        else:
            data = {}
            if callback_url is not None:
                data["callback_url"] = callback_url
            if notification_url is not None:
                data["notification_url"] = notification_url
        if not data or any(key not in ("callback_url", "notification_url") or
                           not isinstance(value, str) for key, value in data.items()):
            raise ValueError("QR integrator configuration must contain URL strings")
        if request_options is not None and not isinstance(request_options, RequestOptions):
            raise ValueError("Param request_options must be a RequestOptions Object")
        source = self.request_options if request_options is None else request_options
        options = RequestOptions(
            access_token=source.access_token or self.request_options.access_token,
            connection_timeout=source.connection_timeout,
            custom_headers=source.custom_headers,
            corporation_id=source.corporation_id,
            integrator_id=source.integrator_id,
            platform_id=source.platform_id,
            max_retries=source.max_retries,
        )
        headers = options.get_headers()
        headers["Content-type"] = self.config.mime_json
        return self._http_client.request(
            "PATCH",
            url=self.config.api_base_url + "/instore/integrator",
            data=JSONEncoder().encode(data),
            headers=headers,
            timeout=options.connection_timeout,
            maxretries=options.max_retries,
        )
