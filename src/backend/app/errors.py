"""Expected failures for routes. These are not HTTP types."""


class NotFoundError(Exception):
    pass


class ConfigError(Exception):
    pass


class ConflictError(Exception):
    pass


class ServiceUnavailableError(Exception):
    """Dependency not configured (e.g. missing OLLAMA_API_KEY)."""


class UpstreamError(Exception):
    """External service failed after a valid request."""
