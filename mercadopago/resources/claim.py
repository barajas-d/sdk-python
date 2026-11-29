"""JSON operations for post-purchase claims and their related resources.

Attachment uploads and binary downloads are not supported by this resource.
"""

from mercadopago.core import MPBase


class Claim(MPBase):
    """Access claim details, evidence, mediation, messages, and history.

    Methods return the transport's ``{"status": ..., "response": ...}``
    envelope unchanged, including responses with no JSON body.
    """

    _BASE_URI = "/post-purchase/v1/claims"

    def get_reason(self, reason_id, request_options=None):
        """Retrieve metadata for a claim reason code."""
        return self._get(
            uri=f"{self._BASE_URI}/reasons/{reason_id}",
            request_options=request_options,
        )

    def search(self, filters=None, request_options=None):
        """Search claims using id, type, stage, status, limit, or offset filters."""
        return self._get(
            uri=f"{self._BASE_URI}/search",
            filters=filters,
            request_options=request_options,
        )

    def get(self, claim_id, request_options=None):
        """Retrieve details of a claim."""
        return self._get(
            uri=f"{self._BASE_URI}/{claim_id}",
            request_options=request_options,
        )

    def upload_shipping_evidence(self, claim_id, evidence_object, request_options=None):
        """Submit JSON shipping evidence with ``type`` and ``value`` fields."""
        if not isinstance(evidence_object, dict):
            raise ValueError("Param evidence_object must be a Dictionary")
        return self._post(
            uri=f"{self._BASE_URI}/{claim_id}/actions/evidences",
            data=evidence_object,
            request_options=request_options,
        )

    def request_mediation(self, claim_id, request_options=None):
        """Escalate a claim to mediation without a request body."""
        return self._post(
            uri=f"{self._BASE_URI}/{claim_id}/actions/open-dispute",
            request_options=request_options,
        )

    def send_message(self, claim_id, message_object, application_id=None,
                     request_options=None):
        """Send a JSON message and optional attachments in a claim thread.

        ``application_id`` is an optional query parameter, not a body field.
        """
        if not isinstance(message_object, dict):
            raise ValueError("Param message_object must be a Dictionary")
        params = {"application_id": application_id} if application_id is not None else None
        return self._post(
            uri=f"{self._BASE_URI}/{claim_id}/actions/send-message",
            data=message_object,
            params=params,
            request_options=request_options,
        )

    def get_file(self, claim_id, file_name, request_options=None):
        """Retrieve JSON attachment metadata by file name (not binary content)."""
        return self._get(
            uri=f"{self._BASE_URI}/{claim_id}/attachments/{file_name}",
            request_options=request_options,
        )

    def get_evidence(self, claim_id, request_options=None):
        """List evidence attached to a claim."""
        return self._get(
            uri=f"{self._BASE_URI}/{claim_id}/evidences",
            request_options=request_options,
        )

    def get_expected_resolutions(self, claim_id, request_options=None):
        """List possible mediation resolutions for a claim."""
        return self._get(
            uri=f"{self._BASE_URI}/{claim_id}/expected-resolutions",
            request_options=request_options,
        )

    def get_messages(self, claim_id, request_options=None):
        """Retrieve a claim's message thread."""
        return self._get(
            uri=f"{self._BASE_URI}/{claim_id}/messages",
            request_options=request_options,
        )

    def get_history(self, claim_id, request_options=None):
        """Retrieve the claim's status history."""
        return self._get(
            uri=f"{self._BASE_URI}/{claim_id}/status_history",
            request_options=request_options,
        )
