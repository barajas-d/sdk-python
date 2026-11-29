"""Wallet Connect agreement, payer token, coupon and discount operations.

All methods return the HTTP transport's response envelope unchanged.  Pass
``request_options`` to override authentication and transport settings per call.
"""

from mercadopago.config.request_options import RequestOptions
from mercadopago.core import MPBase


class WalletConnect(MPBase):
    """Manage Wallet Connect authorization and discount flows.

    ``client_id`` is sent as the ``client.id`` query parameter only for
    agreement operations. ``platform_id`` is sent as ``x-platform-id``;
    it may alternatively be set on the resource's RequestOptions.
    """

    _AGREEMENTS = "/v2/wallet_connect/agreements"

    def _options_with_headers(self, request_options, platform_id=None,
                              payer_token=None):
        """Add operation headers without changing the caller's options."""
        if platform_id is None and payer_token is None:
            return request_options
        original = request_options if request_options is not None else self.request_options
        headers = dict(original.custom_headers or {})
        if payer_token is not None:
            headers["x-payer-token"] = payer_token
        return RequestOptions(
            access_token=original.access_token,
            connection_timeout=original.connection_timeout,
            max_retries=original.max_retries,
            corporation_id=original.corporation_id,
            integrator_id=original.integrator_id,
            platform_id=platform_id if platform_id is not None else original.platform_id,
            custom_headers=headers,
        )

    @staticmethod
    def _client_query(client_id):
        return {"client.id": client_id} if client_id is not None else None

    def create_agreement(self, agreement_object, client_id=None, platform_id=None,
                         request_options=None):
        """Create an agreement with ``return_uri`` and ``external_flow_id``.

        ``agreement_object`` is the JSON request body; optional ``client_id``
        is a query parameter and ``platform_id`` is a header. Returns the
        transport response dict, including the agreement redirect URI.
        """
        if not isinstance(agreement_object, dict):
            raise ValueError("Param agreement_object must be a Dictionary")
        return self._post(
            uri=self._AGREEMENTS,
            data=agreement_object,
            params=self._client_query(client_id),
            request_options=self._options_with_headers(request_options, platform_id),
        )

    def get_agreement(self, agreement_id, client_id=None, platform_id=None,
                      request_options=None):
        """Retrieve an agreement by ID; optionally supply query client ID."""
        return self._get(
            uri=f"{self._AGREEMENTS}/{agreement_id}",
            filters=self._client_query(client_id),
            request_options=self._options_with_headers(request_options, platform_id),
        )

    def revoke_agreement(self, agreement_id, client_id=None, platform_id=None,
                         request_options=None):
        """Revoke an agreement by ID, forwarding the transport response."""
        return self._delete(
            uri=f"{self._AGREEMENTS}/{agreement_id}",
            params=self._client_query(client_id),
            request_options=self._options_with_headers(request_options, platform_id),
        )

    def create_payer_token(self, agreement_id, code, platform_id=None,
                           request_options=None):
        """Exchange an agreement authorization ``code`` for a payer token.

        The agreement ID is in the path and ``code`` is in the JSON body.
        """
        return self._post(
            uri=f"{self._AGREEMENTS}/{agreement_id}/payer_token",
            data={"code": code},
            request_options=self._options_with_headers(request_options, platform_id),
        )

    def validate_coupon(self, coupon_id, payer_token, request_options=None):
        """Validate coupon ``id`` using ``x-payer-token`` in the header."""
        return self._post(
            uri="/v2/wallet_connect/coupons",
            data={"id": coupon_id},
            request_options=self._options_with_headers(request_options,
                                                       payer_token=payer_token),
        )

    def create_discount(self, coupon, amount, payer_token, request_options=None):
        """Create a discount from JSON ``coupon`` and ``amount`` fields.

        ``payer_token`` is sent only in the ``x-payer-token`` header.
        """
        return self._post(
            uri="/v2/wallet_connect/discounts",
            data={"coupon": coupon, "amount": amount},
            request_options=self._options_with_headers(request_options,
                                                       payer_token=payer_token),
        )
