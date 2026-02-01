# server/main.py
from flask import Flask
from flask_jwt_extended import JWTManager
from api.auth import auth_bp
from api.users import users_bp
from api.venues import venues_bp
from api.categories import categories_bp
from api.events import events_bp
# from flask_cors import CORS
from config import Config

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    JWTManager(app)

    # Register blueprints
    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(users_bp, url_prefix="/api/users")
    app.register_blueprint(venues_bp, url_prefix="/api/venues")
    app.register_blueprint(categories_bp, url_prefix="/api/categories")
    app.register_blueprint(events_bp, url_prefix="/api/events")

    return app

if __name__ == "__main__":
    app = create_app()
    app.run(host="localhost", port="5003", debug=True)