
import os
from flask import Flask
from .extensions import db, login_manager, migrate
from .auth.routes import auth_bp
from .main.routes import main_bp
from .api.routes import api_bp

def create_app(config_class=None):
    app = Flask(__name__, static_folder='static', template_folder='templates')
    if config_class:
        app.config.from_object(config_class)
    else:
        from config import Config
        app.config.from_object(Config)

    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(os.path.join(app.root_path, '..', 'instance'), exist_ok=True)

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)

    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(main_bp)
    app.register_blueprint(api_bp, url_prefix='/api')

    with app.app_context():
        db.create_all()

    return app
