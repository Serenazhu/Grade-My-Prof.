import os
import secrets

from flask import Flask


def create_app():
    app = Flask(__name__)
    # Read the secret from the environment; never hard-code it.
    # The random fallback keeps local development working without any setup.
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY') or secrets.token_hex(32)

    from .views import views

    app.register_blueprint(views, url_prefix='/')

    @app.get("/healthz")
    def healthz():
        return "ok", 200

    return app
