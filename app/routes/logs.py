from flask import Blueprint, render_template, request
from flask_login import login_required
from app.models.activity_log import ActivityLog
from app.utils.decorators import owner_required

logs_bp = Blueprint('logs', __name__, url_prefix='/logs')

@logs_bp.route('/')
@login_required
@owner_required
def view_logs():
    page = request.args.get('page', 1, type=int)
    
    logs = ActivityLog.query.order_by(
        ActivityLog.created_at.desc()
    ).paginate(page=page, per_page=50, error_out=False)
    
    return render_template('logs/activity.html', logs=logs)
