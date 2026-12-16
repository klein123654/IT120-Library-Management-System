"""One database connection per web request, and the wiring of the repositories."""
from contextlib import contextmanager

import psycopg
from flask import current_app, g
from psycopg.rows import dict_row

from app.repositories import PostgresBookRepository, PostgresLoanRepository, PostgresMemberRepository
from app.services import LibraryService


def get_conn() -> psycopg.Connection:
    if "db" not in g:
        g.db = psycopg.connect(current_app.config["DATABASE_URL"], row_factory=dict_row, autocommit=True)
    return g.db


def close_conn(_exc=None) -> None:
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def get_service() -> LibraryService:
    """Build the service with the PostgreSQL repositories for this request."""
    if "service" not in g:
        conn = get_conn()

        @contextmanager
        def transaction():
            with conn.transaction():
                yield

        g.service = LibraryService(
            books=PostgresBookRepository(conn),
            members=PostgresMemberRepository(conn),
            loans=PostgresLoanRepository(conn),
            transaction=transaction,
            loan_days=current_app.config["LOAN_DAYS"],
            max_loans_per_member=current_app.config["MAX_LOANS_PER_MEMBER"],
        )
    return g.service
