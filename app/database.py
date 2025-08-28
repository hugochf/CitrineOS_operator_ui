#!/usr/bin/env python3
"""
Database management for ASUKA OCPP Web UI
"""

import logging as std_logging
from contextlib import contextmanager
from typing import List, Dict, Any
import psycopg2
from psycopg2.pool import SimpleConnectionPool
from psycopg2.extras import RealDictCursor
from flask import current_app

logger = std_logging.getLogger(__name__)

# Global connection pool
pool = None


def init_db_pool(config=None):
    """Initialize database connection pool."""
    global pool
    try:
        # Use provided config or get from current app context
        if config is None:
            config = current_app.config

        pool = SimpleConnectionPool(
            1, 20,  # minconn, maxconn
            host=config.DB_HOST,
            port=config.DB_PORT,
            database=config.DB_NAME,
            user=config.DB_USER,
            password=config.DB_PASS,
            cursor_factory=RealDictCursor
        )
        logger.info(
            f"Database pool initialized: {config.DB_HOST}:{config.DB_PORT}/{config.DB_NAME}")
        return True
    except Exception as e:
        logger.error(f"Failed to initialize database pool: {e}")
        return False


@contextmanager
def get_db_connection():
    """Get a database connection from the pool."""
    if pool is None:
        logger.warning(
            "Database pool not initialized - no connection available")
        yield None
    else:
        conn = pool.getconn()
        try:
            yield conn
        finally:
            pool.putconn(conn)


def db_query(query: str, params: tuple = ()) -> List[Dict[str, Any]]:
    """Execute a database query and return results as list of dictionaries."""
    if not pool:
        logger.warning(
            "Database pool not initialized - returning empty result")
        return []

    conn = pool.getconn()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, params)
            return list(cur.fetchall())
    except Exception as e:
        logger.error(f"Database query error: {e}")
        return []
    finally:
        pool.putconn(conn)


def db_execute(query: str, params: tuple = ()) -> int:
    """Execute a database command (INSERT, UPDATE, DELETE)."""
    if not pool:
        logger.warning("Database pool not initialized - operation skipped")
        return 0

    conn = pool.getconn()
    try:
        with conn.cursor() as cur:
            cur.execute(query, params)
            conn.commit()
            return cur.rowcount
    except Exception as e:
        logger.error(f"Database execute error: {e}")
        conn.rollback()
        return 0
    finally:
        pool.putconn(conn)


def close_db_pool():
    """Close the database connection pool."""
    global pool
    if pool is not None:
        pool.closeall()
        pool = None
        logger.info("Database pool closed")
