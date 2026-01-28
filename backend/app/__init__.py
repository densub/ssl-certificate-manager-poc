from flask import Flask
from flask_cors import CORS
import os

def create_app():
    app = Flask(__name__)
    CORS(app)

    # Configuration
    app.config['SECRET_KEY'] = 'dev-secret-key-change-in-production'
    app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'certificates')
    app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

    # Ensure certificates directory exists
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    # Register blueprints
    from app.routes import api_bp
    from app.integration_routes import integration_bp
    from app.application_routes import application_bp
    from app.certificate_routes import certificate_bp
    from app.field_routes import field_bp

    app.register_blueprint(api_bp, url_prefix='/api')
    app.register_blueprint(integration_bp)
    app.register_blueprint(application_bp)
    app.register_blueprint(certificate_bp)
    app.register_blueprint(field_bp)

    return app
