from flask import Blueprint, render_template
from flask_login import login_required, current_user
from app.models.product import Product
from app.models.bill import Bill
from app.models.inventory import Inventory
from app.extensions import db
from sqlalchemy import func
from datetime import datetime, timedelta

dashboard_bp = Blueprint('dashboard', __name__, url_prefix='/dashboard')

@dashboard_bp.route('/')
@login_required
def index():
    """Main dashboard with overview stats"""
    
    # Get today's sales
    today = datetime.utcnow().date()
    today_sales = Bill.query.filter(
        func.date(Bill.created_at) == today
    ).all()
    
    today_revenue = sum(float(bill.total_amount) for bill in today_sales)
    today_profit = sum(float(bill.profit) for bill in today_sales)
    
    # Get low stock items
    low_stock_items = db.session.query(Product, Inventory).join(
        Inventory, Product.id == Inventory.product_id
    ).filter(
        Product.is_active == True,
        Inventory.quantity <= Product.reorder_level
    ).all()
    
    # Get out of stock items
    out_of_stock = db.session.query(Product, Inventory).join(
        Inventory, Product.id == Inventory.product_id
    ).filter(
        Product.is_active == True,
        Inventory.quantity == 0
    ).count()
    
    # Total products
    total_products = Product.query.filter_by(is_active=True).count()
    
    # Recent bills
    recent_bills = Bill.query.order_by(Bill.created_at.desc()).limit(5).all()
    
    # Get pending approvals count (owner only)
    pending_approvals_count = 0
    if current_user.is_owner():
        from app.models.stock_approval import StockApproval
        pending_approvals_count = StockApproval.query.filter_by(status='pending').count()
    
    return render_template('dashboard/index.html',
                         today_revenue=today_revenue,
                         today_profit=today_profit,
                         today_bills_count=len(today_sales),
                         low_stock_count=len(low_stock_items),
                         out_of_stock_count=out_of_stock,
                         total_products=total_products,
                         recent_bills=recent_bills,
                         pending_approvals_count=pending_approvals_count)
