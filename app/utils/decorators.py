from functools import wraps
from flask import flash, redirect, url_for, request
from flask_login import current_user
from app.models.activity_log import ActivityLog
from app.extensions import db

def owner_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('auth.login'))
        
        if not current_user.is_owner():
            flash('Access denied. Owner privileges required.', 'danger')
            return redirect(url_for('analytics.dashboard'))
        
        return f(*args, **kwargs)
    return decorated_function

def log_activity(action, entity_type=None, entity_id=None):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            result = f(*args, **kwargs)
            
            if current_user.is_authenticated:
                log = ActivityLog(
                    user_id=current_user.id,
                    action=action,
                    entity_type=entity_type,
                    entity_id=entity_id,
                    ip_address=request.remote_addr
                )
                db.session.add(log)
                db.session.commit()
            
            return result
        return decorated_function
    return decorator
