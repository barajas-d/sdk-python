"""JSON releases report operations for MercadoPago accounts.

Reports can be generated once, searched, or scheduled via a configuration.
The report download (CSV) endpoint is not part of this resource.
"""

from mercadopago.core import MPBase


class ReleaseReport(MPBase):
    """Manage releases report tasks, configuration, and schedules."""

    _URI = "/v1/account/release_report"

    def get(self, request_options=None):
        """List generated releases reports."""
        return self._get(uri=self._URI, request_options=request_options)

    def create(self, report_object, request_options=None):
        """Generate a report; report_object is a ReportRequest dictionary.

        The request contains ``begin_date`` and ``end_date`` in ISO 8601 format.
        The response contains a task to poll using :meth:`get_task`.
        """
        if not isinstance(report_object, dict):
            raise ValueError("Param report_object must be a Dictionary")
        return self._post(uri=self._URI, data=report_object,
                          request_options=request_options)

    def get_config(self, request_options=None):
        """Retrieve the current scheduled-report configuration."""
        return self._get(uri=self._URI + "/config", request_options=request_options)

    def create_config(self, config_object, request_options=None):
        """Create a scheduled-report configuration from a ReportConfig dictionary."""
        if not isinstance(config_object, dict):
            raise ValueError("Param config_object must be a Dictionary")
        return self._post(uri=self._URI + "/config", data=config_object,
                          request_options=request_options)

    def update_config(self, config_object, request_options=None):
        """Update the scheduled-report configuration with a ReportConfig dictionary."""
        if not isinstance(config_object, dict):
            raise ValueError("Param config_object must be a Dictionary")
        return self._put(uri=self._URI + "/config", data=config_object,
                         request_options=request_options)

    def list_scheduled(self, request_options=None):
        """List scheduled releases reports."""
        return self._get(uri=self._URI + "/list", request_options=request_options)

    def disable_schedule(self, request_options=None):
        """Disable automatic report generation."""
        return self._delete(uri=self._URI + "/schedule", request_options=request_options)

    def enable_schedule(self, request_options=None):
        """Enable automatic report generation using the existing configuration."""
        return self._post(uri=self._URI + "/schedule", request_options=request_options)

    def search(self, filters=None, request_options=None):
        """Search reports; filters may include ``begin_date`` and ``end_date``."""
        return self._get(uri=self._URI + "/search", filters=filters,
                         request_options=request_options)

    def get_task(self, task_id, request_options=None):
        """Retrieve the status of a report-generation task by ID."""
        return self._get(uri=self._URI + "/task/" + str(task_id),
                         request_options=request_options)
