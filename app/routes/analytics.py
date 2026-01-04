from flask import Blueprint, render_template, jsonify, request
from flask_login import login_required
from app.extensions import db
from app.models.bill import Bill
from app.models.bill_item import BillItem
from app.models.product import Product
from app.models.inventory import Inventory
from app.utils.calculations import calculate_reorder_recommendations
from app.utils.decorators import owner_required
from app.services.report_service import (
    generate_sales_report_csv,
    generate_product_sales_report_csv,
    generate_inventory_report_csv
)
from datetime import datetime, timedelta
from sqlalchemy import func
from decimal import Decimal

analytics_bp = Blueprint('analytics', __name__, url_prefix='/analytics')

@analytics_bp.route('/')
@analytics_bp.route('/dashboard')
@login_required
def dashboard():
    # Get date range (default: last 30 days)
    days = request.args.get('days', 30, type=int)
    date_threshold = datetime.utcnow() - timedelta(days=days)
    
    # Total revenue
    total_revenue = db.session.query(func.sum(Bill.total_amount)).filter(
        Bill.created_at >= date_threshold
    ).scalar() or Decimal('0.00')
    
    # Total profit
    total_profit = db.session.query(func.sum(Bill.profit)).filter(
        Bill.created_at >= date_threshold
    ).scalar() or Decimal('0.00')
    
    # Total bills
    total_bills = Bill.query.filter(Bill.created_at >= date_threshold).count()
    
    # Low stock products
    low_stock_products = db.session.query(Product, Inventory).join(
        Inventory
    ).filter(
        Product.is_active == True,
        Inventory.quantity <= Product.reorder_level
    ).all()
    
    # Today's sales
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    today_revenue = db.session.query(func.sum(Bill.total_amount)).filter(
        Bill.created_at >= today_start
    ).scalar() or Decimal('0.00')
    
    # Best selling products
    best_sellers = db.session.query(
        Product.name,
        func.sum(BillItem.quantity).label('total_sold'),
        func.sum(BillItem.subtotal).label('total_revenue')
    ).join(BillItem).join(Bill).filter(
        Bill.created_at >= date_threshold
    ).group_by(Product.id).order_by(
        func.sum(BillItem.quantity).desc()
    ).limit(5).all()
    
    # Reorder recommendations
    reorder_recommendations = calculate_reorder_recommendations(days=30)
    
    return render_template('analytics/dashboard.html',
                         total_revenue=total_revenue,
                         total_profit=total_profit,
                         total_bills=total_bills,
                         today_revenue=today_revenue,
                         low_stock_products=low_stock_products,
                         best_sellers=best_sellers,
                         reorder_recommendations=reorder_recommendations,
                         days=days)

@analytics_bp.route('/api/sales-chart')
@login_required
def sales_chart_data():
    days = request.args.get('days', 30, type=int)
    date_threshold = datetime.utcnow() - timedelta(days=days)
    
    # Daily sales
    daily_sales = db.session.query(
        func.date(Bill.created_at).label('date'),
        func.sum(Bill.total_amount).label('revenue'),
        func.sum(Bill.profit).label('profit')
    ).filter(
        Bill.created_at >= date_threshold
    ).group_by(
        func.date(Bill.created_at)
    ).order_by('date').all()
    
    if not daily_sales:
        # Return empty data if no sales
        return jsonify({
            'labels': [],
            'revenue': [],
            'profit': []
        })
    
    labels = [sale.date.strftime('%Y-%m-%d') for sale in daily_sales]
    revenue_data = [float(sale.revenue) if sale.revenue else 0 for sale in daily_sales]
    profit_data = [float(sale.profit) if sale.profit else 0 for sale in daily_sales]
    
    return jsonify({
        'labels': labels,
        'revenue': revenue_data,
        'profit': profit_data
    })

@analytics_bp.route('/api/category-chart')
@login_required
def category_chart_data():
    days = request.args.get('days', 30, type=int)
    date_threshold = datetime.utcnow() - timedelta(days=days)
    
    category_sales = db.session.query(
        Product.category,
        func.sum(BillItem.subtotal).label('total')
    ).join(BillItem).join(Bill).filter(
        Bill.created_at >= date_threshold
    ).group_by(Product.category).all()
    
    if not category_sales:
        # Return empty data if no sales
        return jsonify({
            'labels': [],
            'data': []
        })
    
    labels = [cat.category for cat in category_sales]
    data = [float(cat.total) if cat.total else 0 for cat in category_sales]
    
    return jsonify({
        'labels': labels,
        'data': data
    })

from app.services.report_service import (
    generate_sales_report_csv,
    generate_product_sales_report_csv,
    generate_inventory_report_csv
)

@analytics_bp.route('/reports')
@login_required
@owner_required
def reports():
    return render_template('analytics/reports.html')

@analytics_bp.route('/reports/sales-csv')
@login_required
@owner_required
def download_sales_report():
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    if start_date:
        start_date = datetime.strptime(start_date, '%Y-%m-%d')
    if end_date:
        end_date = datetime.strptime(end_date, '%Y-%m-%d')
    
    return generate_sales_report_csv(start_date, end_date)

@analytics_bp.route('/reports/product-sales-csv')
@login_required
@owner_required
def download_product_sales_report():
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    if start_date:
        start_date = datetime.strptime(start_date, '%Y-%m-%d')
    if end_date:
        end_date = datetime.strptime(end_date, '%Y-%m-%d')
    
    return generate_product_sales_report_csv(start_date, end_date)

@analytics_bp.route('/reports/inventory-csv')
@login_required
@owner_required
def download_inventory_report():
    return generate_inventory_report_csv()
