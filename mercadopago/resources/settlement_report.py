"""JSON operations for MercadoPago Settlements Reports.

Responses use the standard SDK ``{"status": ..., "response": ...}`` envelope.
Report lists, configuration, and task status are returned as parsed JSON.
"""

from mercadopago.core import MPBase


class SettlementReport(MPBase):
    """Create, configure, schedule, search, and poll settlements reports."""

    _URI = "/v1/account/settlement_report"

    def get(self, request_options=None):
        """Get reports as a JSON ReportListResult."""
        return self._get(uri=self._URI, request_options=request_options)

    def create(self, report_request, request_options=None):
        """Start a one-time report and return the JSON task (HTTP 202).

        ``report_request`` is a ReportRequest dict containing ``begin_date``
        and ``end_date`` in the JSON body, not in the query string.
        """
        if not isinstance(report_request, dict):
            raise ValueError("Param report_request must be a Dictionary")
        if "begin_date" not in report_request or "end_date" not in report_request:
            raise ValueError("report_request requires begin_date and end_date")
        return self._post(uri=self._URI, data=report_request,
                          request_options=request_options)

    def get_config(self, request_options=None):
        """Get the current JSON ReportConfig."""
        return self._get(uri=self._URI + "/config", request_options=request_options)

    def create_config(self, report_config, request_options=None):
        """Create a ReportConfig from a JSON-compatible dict."""
        if not isinstance(report_config, dict):
            raise ValueError("Param report_config must be a Dictionary")
        return self._post(uri=self._URI + "/config", data=report_config,
                          request_options=request_options)

    def update_config(self, report_config, request_options=None):
        """Update the ReportConfig using a JSON-compatible dict."""
        if not isinstance(report_config, dict):
            raise ValueError("Param report_config must be a Dictionary")
        return self._put(uri=self._URI + "/config", data=report_config,
                         request_options=request_options)

    def list_scheduled(self, request_options=None):
        """Get scheduled reports as a JSON ReportListResult."""
        return self._get(uri=self._URI + "/list", request_options=request_options)

    def list_all(self, request_options=None):
        """Get scheduled reports as a JSON ReportListResult."""
        return self._get(uri=self._URI + "/list", request_options=request_options)

    def enable_schedule(self, request_options=None):
        """Enable automatic report generation using the saved configuration."""
        return self._post(uri=self._URI + "/schedule", request_options=request_options)

    def disable_schedule(self, request_options=None):
        """Disable automatic report generation."""
        return self._delete(uri=self._URI + "/schedule", request_options=request_options)

    def search(self, begin_date=None, end_date=None, request_options=None):
        """Search reports with optional date-time query parameters."""
        filters = {}
        if begin_date is not None:
            filters["begin_date"] = begin_date
        if end_date is not None:
            filters["end_date"] = end_date
        return self._get(uri=self._URI + "/search", filters=filters or None,
                         request_options=request_options)

    def get_task(self, task_id, request_options=None):
        """Get the JSON ReportTask by its path ID to poll generation."""
        return self._get(uri=self._URI + "/task/" + str(task_id),
                         request_options=request_options)
