# app/__init__.py
from flask import Flask, render_template, redirect, session
from config import Config

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Register Blueprints (Modules) - Notice how these align perfectly now
    from app.modules.auth.routes import auth_bp
    from app.modules.inventory.routes import inventory_bp
    from app.modules.pos.routes import pos_bp
    from app.modules.finance.routes import finance_bp
    from app.modules.audit.routes import audit_bp
    from app.modules.admin.routes import admin_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(inventory_bp)
    app.register_blueprint(pos_bp)
    app.register_blueprint(finance_bp)
    app.register_blueprint(audit_bp)
    app.register_blueprint(admin_bp)

    # --- CORE UI ROUTES ---
    
    @app.route('/')
    def index():
        """The root URL. Redirects to dashboard if logged in, otherwise to login."""
        if 'user_id' in session:
            return redirect('/dashboard')
        return redirect('/login')

    @app.route('/login')
    def login_page():
        """Serves the login HTML screen."""
        if 'user_id' in session:
            return redirect('/dashboard')
        return render_template('auth/login.html')

    @app.route('/dashboard')
    def dashboard():
        """Serves the main dashboard HTML screen."""
        if 'user_id' not in session:
            return redirect('/login')
        return render_template('dashboard/index.html')

    @app.route('/ping')
    def ping():
        """API Health check."""
        return {"status": "online", "message": "Pharmacy API is running."}

    return app