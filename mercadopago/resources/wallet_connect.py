"""Wallet Connect agreements, payer tokens, coupons and discounts.

Operations use the SDK's authenticated transport and return its usual
``{"status": ..., "response": ...}`` envelope. Request bodies are forwarded
as JSON without imposing a local model on the Wallet Connect API.
"""
from copy import copy

from mercadopago.core import MPBase
from mercadopago.config.request_options import RequestOptions


class WalletConnect(MPBase):
    """Manage the Wallet Connect authorization and discount flow.

    ``client.id`` is an optional query parameter on agreement operations;
    ``x-platform-id`` is an optional header on agreements and payer tokens.
    Coupon and discount requests require an ``x-payer-token`` header.
    """

    @staticmethod
    def _agreement_params(client_id):
        return {"client.id": client_id} if client_id is not None else None

    def _header_options(self, request_options, platform_id=None, payer_token=None):
        """Make per-call headers without modifying shared or caller options."""
        if platform_id is None and payer_token is None:
            return request_options
        source = self.request_options if request_options is None else request_options
        if not isinstance(source, RequestOptions):
            raise ValueError("Param request_options must be a RequestOptions Object")
        options = copy(source)
        if options.access_token is None:
            options.access_token = self.request_options.access_token
        if platform_id is not None:
            options.platform_id = platform_id
        if payer_token is not None:
            headers = dict(source.custom_headers or {})
            headers["x-payer-token"] = payer_token
            options.custom_headers = headers
        return options

    def create_agreement(self, agreement_object, request_options=None,
                         client_id=None, platform_id=None):
        """POST an agreement body to ``/v2/wallet_connect/agreements``.

        Args:
            agreement_object: JSON-compatible agreement request body.
            request_options: Optional per-call :class:`RequestOptions`.
            client_id: Optional ``client.id`` query value.
            platform_id: Optional ``x-platform-id`` header value.
        """
        return self._post(
            uri="/v2/wallet_connect/agreements", data=agreement_object,
            params=self._agreement_params(client_id),
            request_options=self._header_options(request_options, platform_id),
        )

    def get_agreement(self, agreement_id, request_options=None,
                      client_id=None, platform_id=None):
        """GET an agreement by ID, optionally forwarding client and platform."""
        return self._get(
            uri=f"/v2/wallet_connect/agreements/{agreement_id}",
            filters=self._agreement_params(client_id),
            request_options=self._header_options(request_options, platform_id),
        )

    def delete_agreement(self, agreement_id, request_options=None,
                         client_id=None, platform_id=None):
        """DELETE an agreement by ID, optionally forwarding client and platform."""
        return self._delete(
            uri=f"/v2/wallet_connect/agreements/{agreement_id}",
            params=self._agreement_params(client_id),
            request_options=self._header_options(request_options, platform_id),
        )

    def create_payer_token(self, agreement_id, token_object, request_options=None,
                           platform_id=None):
        """POST the authorization-code body for an agreement's payer token."""
        return self._post(
            uri=f"/v2/wallet_connect/agreements/{agreement_id}/payer_token",
            data=token_object,
            request_options=self._header_options(request_options, platform_id),
        )

    def validate_coupon(self, coupon_object, payer_token, request_options=None):
        """POST a coupon body with the required ``x-payer-token`` header."""
        if payer_token is None:
            raise ValueError("payer_token is required")
        return self._post(
            uri="/v2/wallet_connect/coupons", data=coupon_object,
            request_options=self._header_options(request_options, payer_token=payer_token),
        )

    def create_discount(self, discount_object, payer_token, request_options=None):
        """POST a discount body with the required ``x-payer-token`` header."""
        if payer_token is None:
            raise ValueError("payer_token is required")
        return self._post(
            uri="/v2/wallet_connect/discounts", data=discount_object,
            request_options=self._header_options(request_options, payer_token=payer_token),
        )
