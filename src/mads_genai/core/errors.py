"""Exceptions raised by mads_genai.

All exceptions derive from :class:`MadsGenAIError`, so the CLI can catch a
single base class and turn any expected error into a readable message.
"""


class MadsGenAIError(Exception):
    """Base class for all expected errors of mads_genai."""


class RegistryError(MadsGenAIError):
    """Base class for all server registry errors."""


class ServerExistsError(RegistryError):
    """Raised when adding a server whose name is already taken."""


class ServerNotFoundError(RegistryError):
    """Raised when a server name is not registered."""


class InvalidServerNameError(RegistryError):
    """Raised when a server name contains unsupported characters."""


class ServerUnavailableError(MadsGenAIError):
    """Raised when a server cannot be reached or rejects the request."""


class SelectionError(MadsGenAIError):
    """Raised when no server or model could be determined."""
