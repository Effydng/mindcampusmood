from flask import Flask, jsonify

from config import Config
from .models import db
from . import identity_models


def create_app(config_object=Config):
    app = Flask(__name__)
    app.config.from_object(config_object)
    db.init_app(app)

    from .community import bp as community_bp
    from .library import bp as library_bp
    from .moderation import bp as moderation_bp
    from .identity_routes import bp as identity_bp

    app.register_blueprint(community_bp, url_prefix="/api")
    app.register_blueprint(library_bp, url_prefix="/api")
    app.register_blueprint(moderation_bp, url_prefix="/api")
    app.register_blueprint(identity_bp, url_prefix="/api")

    @app.after_request
    def allow_app_to_call(resp):
        resp.headers["Access-Control-Allow-Origin"] = "*"
        resp.headers["Access-Control-Allow-Headers"] = "Content-Type, X-Anon-Token, X-Role"
        resp.headers["Access-Control-Allow-Methods"] = "GET, POST, DELETE, OPTIONS"
        return resp

    @app.errorhandler(404)
    def not_found(_e):
        return jsonify(error="not found"), 404

    @app.errorhandler(400)
    def bad_request(e):
        return jsonify(error=getattr(e, "description", "bad request")), 400

    @app.get("/api/health")
    def health():
        return jsonify(status="ok", module="peer-support")

    with app.app_context():
        db.create_all()

    return app