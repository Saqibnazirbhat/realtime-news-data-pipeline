"""Domain-specific exceptions for the RSS-news scraping pipeline.

Typed exceptions let callers distinguish *expected* failure modes (a flaky
proxy, an unparseable feed) from genuine programming errors, instead of
catching a blanket ``Exception``.
"""


class PipelineError(Exception):
    """Base class for all pipeline errors."""


class FetchError(PipelineError):
    """Raised when remote content cannot be retrieved over HTTP."""


class ParseError(PipelineError):
    """Raised when fetched content cannot be parsed into news items."""


class ValidationError(PipelineError):
    """Raised when a news record fails a quality check."""


class ProxyError(PipelineError):
    """Raised when no healthy proxy is available or proxy handling fails."""


class ExportError(PipelineError):
    """Raised when a record cannot be published to the Kafka broker."""
