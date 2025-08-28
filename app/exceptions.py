#!/usr/bin/env python3
"""
Custom exceptions for ASUKA OCPP Web UI
"""


class OCPPError(Exception):
    """Base exception for OCPP-related errors."""
    pass


class DatabaseError(OCPPError):
    """Database operation error."""
    pass


class AuthenticationError(OCPPError):
    """Authentication error."""
    pass


class ValidationError(OCPPError):
    """Input validation error."""
    pass


class APIError(OCPPError):
    """External API error."""
    pass


class ConfigurationError(OCPPError):
    """Configuration error."""
    pass
