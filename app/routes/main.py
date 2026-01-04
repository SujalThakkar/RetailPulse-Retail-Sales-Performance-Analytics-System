from flask import Blueprint, render_template, redirect, url_for, send_from_directory
from flask_login import current_user
import os

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    """Home page - redirect based on authentication status"""
    if current_user.is_authenticated:
        # Redirect authenticated users to dashboard
        return redirect(url_for('analytics.dashboard'))
    else:
        # Redirect unauthenticated users to login
        return redirect(url_for('auth.login'))

@main_bp.route('/favicon.ico')
def favicon():
    """Serve favicon to prevent 404 errors"""
    return send_from_directory(
        os.path.join(main_bp.root_path, '..', 'static'),
        'favicon.ico',
        mimetype='image/vnd.microsoft.icon'
    )
