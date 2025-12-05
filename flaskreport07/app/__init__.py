from typing import Optional, Union
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate


# Initialize extensions (but don't bind to app yet)
db = SQLAlchemy()
migrate = Migrate()


def create_app(config: Optional[Union[str, object]] = None) -> Flask:
    """Create and configure the Flask application.

    Args:
        config: Either an import path string (e.g. 'config.Config') or
            a configuration object. If None, the function will attempt
            to load 'config.Config'.

    Returns:
        Configured Flask application instance.
    """
    app = Flask(__name__)

    # Load configuration (accept either string import path or object)
    if config is None:
        config = 'config.Config'

    if isinstance(config, str):
        app.config.from_object(config)
    else:
        # config can be a class or object with attributes
        app.config.from_object(config)

    # Initialize extensions with app
    db.init_app(app)
    migrate.init_app(app, db)

    # Register blueprints. Use a relative import to avoid top-level
    # circular-import problems when the package is imported elsewhere.
    try:
        from .routes import main_bp
        app.register_blueprint(main_bp)
    except Exception as exc:  # catch import/registration errors for clarity
        # It's useful to surface a clearer message during development
        # while still allowing the app to be created for tests/tools.
        app.logger.debug('Could not register main_bp: %s', exc)

    return app