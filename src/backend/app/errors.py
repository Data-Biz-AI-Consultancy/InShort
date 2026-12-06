"""Expected failures for routes. These are not HTTP types."""


class NotFoundError(Exception):
    pass


class ConfigError(Exception):
    pass


class ConflictError(Exception):
    pass
