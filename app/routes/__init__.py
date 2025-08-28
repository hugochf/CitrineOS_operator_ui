#!/usr/bin/env python3
"""
Routes package for ASUKA OCPP Web UI
"""

from flask import Blueprint
from .auth_routes import auth_bp
from .api_routes import api_bp
from .operation_routes import operation_bp
from .main_routes import main_bp


def register_blueprints(app):
    """Register all blueprints with the Flask app."""
    app.register_blueprint(auth_bp)
    app.register_blueprint(api_bp)
    app.register_blueprint(operation_bp)
    app.register_blueprint(main_bp)
