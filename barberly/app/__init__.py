from flask import Flask
from config import Config
from db import init_db, close_db


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)


    app.teardown_appcontext(close_db)


    with app.app_context():
        init_db()


    from app.routes import register_routes
    register_routes(app)

    return app
