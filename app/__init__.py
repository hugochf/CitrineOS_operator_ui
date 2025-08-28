#!/usr/bin/env python3
"""
ASUKA OCPP v2.0.1 Web UI - Flask Application Factory
"""

import logging as std_logging
import signal
import sys
from flask import Flask

from .config import Config
from .database import init_db_pool, close_db_pool
from .logging import setup_logging
from .routes import register_blueprints


def create_app(config_class=Config):
    """Application factory function"""
    # Create Flask app
    app = Flask(__name__)

    # Load config
    config_instance = config_class()
    app.config.from_object(config_instance)

    # Manually set config values to ensure they're available
    app.config['AUTH_USERNAME'] = config_instance.AUTH_USERNAME
    app.config['AUTH_PASSWORD'] = config_instance.AUTH_PASSWORD
    app.config['JWT_SECRET'] = config_instance.JWT_SECRET
    app.config['JWT_TIMEOUT_HOURS'] = config_instance.JWT_TIMEOUT_HOURS
    app.config['DB_HOST'] = config_instance.DB_HOST
    app.config['DB_PORT'] = config_instance.DB_PORT
    app.config['DB_NAME'] = config_instance.DB_NAME
    app.config['DB_USER'] = config_instance.DB_USER
    app.config['DB_PASS'] = config_instance.DB_PASS
    app.config['CORE_BASE_URL'] = config_instance.CORE_BASE_URL
    app.config['TENANT_ID'] = config_instance.TENANT_ID
    app.config['FLASK_HOST'] = config_instance.FLASK_HOST
    app.config['FLASK_PORT'] = config_instance.FLASK_PORT

    # Setup logging
    setup_logging()
    logger = std_logging.getLogger(__name__)

    # Initialize database pool (optional for development)
    db_initialized = init_db_pool(config_class())
    if db_initialized:
        logger.info("Database pool initialized successfully")
    else:
        logger.warning(
            "Database pool initialization failed - some features may not work")

    # Register blueprints
    register_blueprints(app)

    # Context processor to make config available to all templates
    @app.context_processor
    def inject_config():
        return {
            'core_url': app.config.get('CORE_BASE_URL', 'N/A'),
            'tenant_id': app.config.get('TENANT_ID', 'N/A'),
            'db_host': app.config.get('DB_HOST', 'N/A'),
            'db_port': app.config.get('DB_PORT', 'N/A'),
            'db_name': app.config.get('DB_NAME', 'N/A')
        }

    # Setup signal handlers for graceful shutdown
    def signal_handler(signum, frame):
        logger.info("Received shutdown signal, closing application...")
        close_db_pool()
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    logger.info("Application factory completed successfully")
    return app
