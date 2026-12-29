# implementation/pancake_poc/db.py

from __future__ import annotations

import psycopg2

from psycopg2.extensions import connection as pgconnection

from .config import settings


def get_conn_pancake() -> pgconnection:
    """Return a psycopg2 connection to the PANCAKE database."""
    return psycopg2.connect(
        dbname=settings.pancake_db_name,
        user=settings.db_user,
        password=settings.db_password,
        host=settings.db_host,
        port=settings.db_port,
    )

def get_conn_traditional() -> pgconnection:
    """Return a psycopg2 connection to the Traditional database."""
    return psycopg2.connect(
        dbname=settings.traditional_db_name,
        user=settings.db_user,
        password=settings.db_password,
        host=settings.db_host,
        port=settings.db_port,
    )

