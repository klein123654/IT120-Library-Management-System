"""Flask application factory."""
from datetime import date

from flask import Flask

from app.config import Config
from app.db import close_conn


def create_app(config_object=Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_object)

    from app.routes import books, loans, main, members

    app.register_blueprint(main.bp)
    app.register_blueprint(books.bp)
    app.register_blueprint(members.bp)
    app.register_blueprint(loans.bp)
    app.teardown_appcontext(close_conn)

    @app.context_processor
    def inject_globals():
        return {"app_name": app.config["APP_NAME"], "today": date.today()}

    return app
