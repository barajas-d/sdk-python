"""JSON post-purchase claims, messages, shipping evidence and resolutions.

All methods return the transport's raw ``{"status": ..., "response": ...}``
dictionary. Attached files are represented by metadata; binary transfers and
multipart uploads are not supported by this resource.
"""
from urllib.parse import quote

from mercadopago.core import MPBase


class Claim(MPBase):
    """Access post-purchase claims through the authenticated JSON transport."""

    _BASE = "/post-purchase/v1/claims"

    def get_reason(self, reason_id, request_options=None):
        """Get the description and metadata of a claim reason."""
        return self._get(
            uri=f"{self._BASE}/reasons/{reason_id}",
            request_options=request_options,
        )

    def search(self, filters=None, request_options=None):
        """Search claims using a dict of query filters (such as status and limit)."""
        return self._get(
            uri=f"{self._BASE}/search", filters=filters,
            request_options=request_options,
        )

    def get(self, claim_id, request_options=None):
        """Get a claim's details."""
        return self._get(
            uri=f"{self._BASE}/{claim_id}", request_options=request_options,
        )

    def upload_shipping_evidence(self, claim_id, evidence, request_options=None):
        """Submit JSON shipping evidence, e.g. type and tracking-code value."""
        if not isinstance(evidence, dict):
            raise ValueError("Param evidence must be a Dictionary")
        return self._post(
            uri=f"{self._BASE}/{claim_id}/actions/evidences",
            data=evidence, request_options=request_options,
        )

    def request_mediation(self, claim_id, request_options=None):
        """Escalate a claim to mediation; this action has no request body."""
        return self._post(
            uri=f"{self._BASE}/{claim_id}/actions/open-dispute",
            request_options=request_options,
        )

    def send_message(self, claim_id, message, application_id=None, request_options=None):
        """Send a JSON message, optionally for the given application ID."""
        if not isinstance(message, dict):
            raise ValueError("Param message must be a Dictionary")
        params = {"application_id": application_id} if application_id is not None else None
        return self._post(
            uri=f"{self._BASE}/{claim_id}/actions/send-message",
            data=message, params=params, request_options=request_options,
        )

    def get_file(self, claim_id, file_name, request_options=None):
        """Get attachment metadata (not the binary contents) by filename."""
        return self._get(
            uri=f"{self._BASE}/{claim_id}/attachments/{quote(str(file_name), safe='')}",
            request_options=request_options,
        )

    def get_evidence(self, claim_id, request_options=None):
        """List the evidence associated with a claim."""
        return self._get(
            uri=f"{self._BASE}/{claim_id}/evidences",
            request_options=request_options,
        )

    def get_expected_resolutions(self, claim_id, request_options=None):
        """List possible resolutions at the mediation stage."""
        return self._get(
            uri=f"{self._BASE}/{claim_id}/expected-resolutions",
            request_options=request_options,
        )

    def get_messages(self, claim_id, request_options=None):
        """List the messages in a claim thread."""
        return self._get(
            uri=f"{self._BASE}/{claim_id}/messages",
            request_options=request_options,
        )

    def get_history(self, claim_id, request_options=None):
        """List the claim's status history."""
        return self._get(
            uri=f"{self._BASE}/{claim_id}/status_history",
            request_options=request_options,
        )
