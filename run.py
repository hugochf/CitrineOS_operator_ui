#!/usr/bin/env python3
"""
Main entry point for ASUKA OCPP Web UI
"""

import logging
from app import create_app
from app.config import Config

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main():
    """Main application entry point."""
    try:
        # Create Flask app using factory pattern
        app = create_app(Config)

        # Run the application
        logger.info(
            f"Starting Flask app on {Config().FLASK_HOST}:{Config().FLASK_PORT}")
        app.run(
            host=Config().FLASK_HOST,
            port=Config().FLASK_PORT,
            debug=False,
            use_reloader=False
        )
    except Exception as e:
        logger.error(f"Failed to start application: {e}")
        raise


if __name__ == "__main__":
    main()
