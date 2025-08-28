#!/usr/bin/env python3
"""
Logging setup for ASUKA OCPP Web UI
"""

import logging
import logging.handlers
import os
from datetime import datetime


def setup_logging():
    """Setup application logging with rotation and proper formatting."""

    # Create logs directory if it doesn't exist
    os.makedirs('logs', exist_ok=True)

    # Configure root logger
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            # Console handler
            logging.StreamHandler(),

            # File handler with rotation
            logging.handlers.RotatingFileHandler(
                'logs/app.log',
                maxBytes=10*1024*1024,  # 10MB
                backupCount=5,
                encoding='utf-8'
            )
        ]
    )

    # Set specific loggers
    logging.getLogger('werkzeug').setLevel(logging.INFO)
    logging.getLogger('psycopg2').setLevel(logging.WARNING)

    logger = logging.getLogger(__name__)
    logger.info("Logging setup completed")
