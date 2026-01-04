from flask import Flask, render_template
from flask_login import current_user
from app.config import Config
from app.extensions import db, login_manager, migrate
from datetime import datetime


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    # Initialize extensions
    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)
    
    # Configure login
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'warning'
    
    # User loader for Flask-Login
    from app.models.user import User
    
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
    
    # Context processor for global template variables
    @app.context_processor
    def inject_global_vars():
        """Inject variables available to all templates"""
        pending_count = 0
        
        # Get pending approvals count for owners
        if current_user.is_authenticated and hasattr(current_user, 'is_owner'):
            try:
                if current_user.is_owner():
                    from app.models.stock_approval import StockApproval
                    pending_count = StockApproval.query.filter_by(status='pending').count()
            except:
                pending_count = 0
        
        return dict(
            pending_count=pending_count,
            current_year=datetime.utcnow().year
        )
    
    # Register blueprints
    from app.routes.auth import auth_bp
    from app.routes.products import products_bp
    from app.routes.inventory import inventory_bp
    from app.routes.billing import billing_bp
    from app.routes.analytics import analytics_bp
    from app.routes.logs import logs_bp
    from app.routes.main import main_bp
    
    app.register_blueprint(auth_bp)
    app.register_blueprint(products_bp)
    app.register_blueprint(inventory_bp)
    app.register_blueprint(billing_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(logs_bp)
    app.register_blueprint(main_bp)
    
    # Error handlers
    @app.errorhandler(404)
    def not_found(error):
        return render_template('errors/404.html'), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return render_template('errors/500.html'), 500
    
    return app
