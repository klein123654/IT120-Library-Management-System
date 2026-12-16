import os
import socket

from flask import Blueprint, jsonify, render_template

from app.db import get_conn, get_service

bp = Blueprint("main", __name__)


@bp.get("/")
def dashboard():
    return render_template("dashboard.html", stats=get_service().dashboard())


@bp.get("/health")
def health():
    """Shows that the web container can reach the database container."""
    try:
        row = get_conn().execute(
            "SELECT version() AS version, current_database() AS db, inet_server_addr()::text AS db_ip"
        ).fetchone()
        return jsonify(
            status="ok",
            web_container=socket.gethostname(),
            database=row["db"],
            database_host=os.environ.get("DB_HOST", "localhost"),
            database_ip=row["db_ip"],
            postgres_version=row["version"].split(",")[0],
        )
    except Exception as exc:  # report, don't crash, so the healthcheck can see it
        return jsonify(status="error", error=str(exc)), 503
