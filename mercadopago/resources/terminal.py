"""Point terminal actions for the MercadoPago Terminals API.

Terminal print actions are separate from :class:`~mercadopago.resources.point.Point`
payment intents. The methods return the transport response dictionary, with
``status`` and parsed JSON ``response`` keys.
"""
from mercadopago.core import MPBase


class Terminal(MPBase):
    """Manage print actions and list registered Point terminals."""

    def create_action(self, action_object, request_options=None):
        """Send a print action to a terminal.

        ``action_object`` is the JSON body, with ``type`` (``PRINT_INFO``
        or ``PRINT_DTE``), ``external_reference``, ``config`` (including
        ``device_id``), and ``content`` (image ``source`` or ``dte_data``).
        Returns the transport response dictionary.
        """
        if not isinstance(action_object, dict):
            raise ValueError("Param action_object must be a Dictionary")

        return self._post(
            uri="/terminals/v1/actions",
            data=action_object,
            request_options=request_options,
        )

    def get_action(self, action_id, request_options=None):
        """Get an action's current status by ID; return the transport dictionary."""
        return self._get(
            uri="/terminals/v1/actions/" + str(action_id),
            request_options=request_options,
        )

    def cancel_action(self, action_id, request_options=None):
        """Cancel an action by ID using a bodyless POST."""
        return self._post(
            uri="/terminals/v1/actions/" + str(action_id) + "/cancel",
            request_options=request_options,
        )

    def list_all(self, request_options=None):
        """List registered terminals; return the transport response dictionary."""
        return self._get(
            uri="/terminals/v1/list",
            request_options=request_options,
        )

    def update_operation_mode(self, terminals, request_options=None):
        """PATCH terminal setup with a JSON body containing ``terminals``.

        ``terminals`` is a dictionary with a ``terminals`` list; each entry
        contains an ``id`` and ``operating_mode`` (``PDV`` or ``STANDALONE``).
        Returns the transport response dictionary.
        """
        from json.encoder import JSONEncoder

        if not isinstance(terminals, dict):
            raise ValueError("Param terminals must be a Dictionary")

        options = self._MPBase__check_request_options(request_options)
        headers = self._MPBase__check_headers(
            options, {"Content-type": self.config.mime_json})
        return self._MPBase__http_client.request(
            "PATCH",
            url=self.config.api_base_url + "/terminals/v1/setup",
            data=JSONEncoder().encode(terminals),
            headers=headers,
            timeout=options.connection_timeout,
            maxretries=options.max_retries,
        )
