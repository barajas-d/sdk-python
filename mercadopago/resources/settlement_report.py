"""JSON settlements report operations for MercadoPago accounts.

Generate, search and schedule reports without downloading CSV files.
"""

from mercadopago.core import MPBase


class SettlementReport(MPBase):
    """Manage settlements report tasks, configuration, and schedules."""

    _URI = "/v1/account/settlement_report"

    def get(self, request_options=None):
        """List generated settlements reports."""
        return self._get(uri=self._URI, request_options=request_options)

    def create(self, report_object, request_options=None):
        """Generate a report for the ``begin_date`` and ``end_date`` in the body.

        The response contains a task ID that can be passed to :meth:`get_task`.
        """
        if not isinstance(report_object, dict):
            raise ValueError("Param report_object must be a Dictionary")
        return self._post(uri=self._URI, data=report_object,
                          request_options=request_options)

    def get_config(self, request_options=None):
        """Retrieve the current scheduled-report configuration."""
        return self._get(uri=self._URI + "/config", request_options=request_options)

    def create_config(self, config_object, request_options=None):
        """Create a scheduled-report configuration from a dictionary."""
        if not isinstance(config_object, dict):
            raise ValueError("Param config_object must be a Dictionary")
        return self._post(uri=self._URI + "/config", data=config_object,
                          request_options=request_options)

    def update_config(self, config_object, request_options=None):
        """Update the scheduled-report configuration from a dictionary."""
        if not isinstance(config_object, dict):
            raise ValueError("Param config_object must be a Dictionary")
        return self._put(uri=self._URI + "/config", data=config_object,
                         request_options=request_options)

    def list_scheduled(self, request_options=None):
        """List scheduled settlements reports."""
        return self._get(uri=self._URI + "/list", request_options=request_options)

    def disable_schedule(self, request_options=None):
        """Disable automatic settlements report generation."""
        return self._delete(uri=self._URI + "/schedule", request_options=request_options)

    def enable_schedule(self, request_options=None):
        """Enable automatic generation using the current configuration."""
        return self._post(uri=self._URI + "/schedule", request_options=request_options)

    def search(self, filters=None, request_options=None):
        """Search reports using ``begin_date`` and ``end_date`` query filters."""
        return self._get(uri=self._URI + "/search", filters=filters,
                         request_options=request_options)

    def get_task(self, task_id, request_options=None):
        """Retrieve the status of a report-generation task by ID."""
        return self._get(uri=self._URI + "/task/" + str(task_id),
                         request_options=request_options)
