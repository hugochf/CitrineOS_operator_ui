#!/usr/bin/env python3
"""
Authentication management for ASUKA OCPP Web UI
"""

import logging as std_logging
from datetime import datetime, timedelta, timezone
from functools import wraps
import jwt
from flask import request, redirect, current_app

logger = std_logging.getLogger(__name__)


def create_jwt_token(username: str) -> str:
    """Create a JWT token for the given username."""
    payload = {
        'username': username,
        'exp': datetime.now(timezone.utc) + timedelta(hours=current_app.config['JWT_TIMEOUT_HOURS']),
        'iat': datetime.now(timezone.utc)
    }
    return jwt.encode(payload, current_app.config['JWT_SECRET'], algorithm='HS256')


def verify_jwt_token(token: str) -> dict:
    """Verify and decode a JWT token."""
    try:
        payload = jwt.decode(
            token, current_app.config['JWT_SECRET'], algorithms=['HS256'])
        return payload
    except jwt.ExpiredSignatureError:
        logger.warning("JWT token expired")
        return None
    except jwt.InvalidTokenError as e:
        logger.warning(f"Invalid JWT token: {e}")
        return None


def authenticate_user(username: str, password: str) -> bool:
    """Authenticate user credentials."""
    return (username == current_app.config['AUTH_USERNAME'] and
            password == current_app.config['AUTH_PASSWORD'])


def login_required(f):
    """Decorator to require login for protected routes."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token = request.cookies.get('auth_token')
        if not token:
            return redirect('/login')

        payload = verify_jwt_token(token)
        if not payload:
            return redirect('/login')

        return f(*args, **kwargs)
    return decorated_function
