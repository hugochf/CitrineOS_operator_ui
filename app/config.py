#!/usr/bin/env python3
"""
Configuration management for ASUKA OCPP Web UI
"""

import os
import json
from typing import Dict, Any


def load_config() -> Dict[str, Any]:
    """Load configuration from config.json file."""
    try:
        with open('config.json', 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        return {
            "database": {
                "host": "iilocpp.ddns-ip.net",
                "port": 5432,
                "dbname": "citrine",
                "user": "citrine",
                "password": "citrine"
            },
            "core": {
                "base_url": "http://iilocpp.ddns-ip.net:8080",
                "tenant_id": "1"
            },
            "auth": {
                "username": "asuka",
                "password": "asuka123",
                "jwt_secret": "your-super-secret-jwt-key-change-this-in-production",
                "jwt_timeout_hours": 24
            }
        }
    except json.JSONDecodeError as e:
        print(f"Invalid config.json: {e}")
        return load_config()


class Config:
    """Configuration class that loads and provides access to all settings"""

    def __init__(self):
        config_data = load_config()

        # Database configuration
        self.DB_HOST = os.getenv("DB_HOST", config_data["database"]["host"])
        self.DB_PORT = int(
            os.getenv("DB_PORT", str(config_data["database"]["port"])))
        self.DB_NAME = os.getenv("DB_NAME", config_data["database"]["dbname"])
        self.DB_USER = os.getenv("DB_USER", config_data["database"]["user"])
        self.DB_PASS = os.getenv(
            "DB_PASS", config_data["database"]["password"])

        # Core API configuration
        self.CORE_BASE_URL = os.getenv(
            "CORE_BASE_URL", config_data["core"]["base_url"])
        self.TENANT_ID = os.getenv(
            "TENANT_ID", config_data["core"]["tenant_id"])

        # Flask configuration
        self.FLASK_HOST = os.getenv("FLASK_HOST", "0.0.0.0")
        self.FLASK_PORT = int(os.getenv("FLASK_PORT", "8089"))

        # JWT configuration
        self.JWT_SECRET = config_data.get("auth", {}).get(
            "jwt_secret", "your-super-secret-jwt-key-change-this-in-production")
        self.JWT_TIMEOUT_HOURS = config_data.get(
            "auth", {}).get("jwt_timeout_hours", 24)
        self.AUTH_USERNAME = config_data.get(
            "auth", {}).get("username", "asuka")
        self.AUTH_PASSWORD = config_data.get(
            "auth", {}).get("password", "asuka123")

        # Flask secret key
        self.SECRET_KEY = self.JWT_SECRET
