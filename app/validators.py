#!/usr/bin/env python3
"""
Input validation for ASUKA OCPP Web UI
"""

import re
from typing import Optional
from .exceptions import ValidationError


def validate_station_id(station_id: str) -> str:
    """Validate station ID format."""
    if not station_id or not station_id.strip():
        raise ValidationError("Station ID is required")

    station_id = station_id.strip()

    # Station ID should be alphanumeric and start with letters
    if not re.match(r'^[a-zA-Z][a-zA-Z0-9_-]*$', station_id):
        raise ValidationError(
            "Station ID must start with a letter and contain only letters, numbers, hyphens, and underscores")

    if len(station_id) > 50:
        raise ValidationError("Station ID must be 50 characters or less")

    return station_id


def validate_id_token(id_token: str) -> str:
    """Validate ID token format."""
    if not id_token or not id_token.strip():
        raise ValidationError("ID Token is required")

    id_token = id_token.strip()

    if len(id_token) > 36:
        raise ValidationError("ID Token must be 36 characters or less")

    return id_token


def validate_evse_id(evse_id: str) -> int:
    """Validate EVSE ID."""
    try:
        evse_id_int = int(evse_id)
        if evse_id_int < 1:
            raise ValidationError("EVSE ID must be 1 or greater")
        return evse_id_int
    except ValueError:
        raise ValidationError("EVSE ID must be a valid integer")


def validate_transaction_id(transaction_id: str) -> str:
    """Validate transaction ID format."""
    if not transaction_id or not transaction_id.strip():
        raise ValidationError("Transaction ID is required")

    transaction_id = transaction_id.strip()

    if len(transaction_id) > 36:
        raise ValidationError("Transaction ID must be 36 characters or less")

    return transaction_id


def validate_url(url: str) -> str:
    """Validate URL format."""
    if not url or not url.strip():
        raise ValidationError("URL is required")

    url = url.strip()

    # Basic URL validation
    if not re.match(r'^https?://[^\s/$.?#].[^\s]*$', url):
        raise ValidationError("Invalid URL format")

    return url


def validate_positive_integer(value: str, field_name: str) -> int:
    """Validate positive integer."""
    try:
        value_int = int(value)
        if value_int < 0:
            raise ValidationError(f"{field_name} must be 0 or greater")
        return value_int
    except ValueError:
        raise ValidationError(f"{field_name} must be a valid integer")
