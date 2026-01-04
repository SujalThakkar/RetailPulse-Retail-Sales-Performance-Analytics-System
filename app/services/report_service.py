import pandas as pd
from datetime import datetime
from io import StringIO
from flask import make_response
from app.models.bill import Bill
from app.models.bill_item import BillItem
from app.models.product import Product
from app.models.user import User
from app.extensions import db

def generate_sales_report_csv(start_date=None, end_date=None):
    """Generate sales report in CSV format"""
    
    query = db.session.query(
        Bill.bill_number,
        Bill.created_at,
        Bill.total_amount,
        Bill.profit,
        Bill.payment_method,
        User.username
    ).join(User, Bill.created_by == User.id)
    
    if start_date:
        query = query.filter(Bill.created_at >= start_date)
    if end_date:
        query = query.filter(Bill.created_at <= end_date)
    
    bills = query.all()
    
    # Convert to DataFrame
    data = []
    for bill in bills:
        data.append({
            'Bill Number': bill.bill_number,
            'Date': bill.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'Total Amount': float(bill.total_amount),
            'Profit': float(bill.profit),
            'Payment Method': bill.payment_method,
            'Created By': bill.username
        })
    
    if not data:
        data = [{'Bill Number': 'No data', 'Date': '', 'Total Amount': 0, 'Profit': 0, 'Payment Method': '', 'Created By': ''}]
    
    df = pd.DataFrame(data)
    
    # Generate CSV
    output = StringIO()
    df.to_csv(output, index=False)
    output.seek(0)
    
    response = make_response(output.getvalue())
    response.headers['Content-Disposition'] = f'attachment; filename=sales_report_{datetime.now().strftime("%Y%m%d")}.csv'
    response.headers['Content-Type'] = 'text/csv'
    
    return response

def generate_product_sales_report_csv(start_date=None, end_date=None):
    """Generate product-wise sales report"""
    
    query = db.session.query(
        Product.name,
        Product.category,
        db.func.sum(BillItem.quantity).label('units_sold'),
        db.func.sum(BillItem.subtotal).label('revenue'),
        db.func.sum((BillItem.unit_price - BillItem.unit_cost) * BillItem.quantity).label('profit')
    ).join(BillItem).join(Bill)
    
    if start_date:
        query = query.filter(Bill.created_at >= start_date)
    if end_date:
        query = query.filter(Bill.created_at <= end_date)
    
    products = query.group_by(Product.id).all()
    
    # Convert to DataFrame
    data = []
    for product in products:
        data.append({
            'Product Name': product.name,
            'Category': product.category,
            'Units Sold': product.units_sold or 0,
            'Revenue': float(product.revenue or 0),
            'Profit': float(product.profit or 0)
        })
    
    if not data:
        data = [{'Product Name': 'No data', 'Category': '', 'Units Sold': 0, 'Revenue': 0, 'Profit': 0}]
    
    df = pd.DataFrame(data)
    
    # Generate CSV
    output = StringIO()
    df.to_csv(output, index=False)
    output.seek(0)
    
    response = make_response(output.getvalue())
    response.headers['Content-Disposition'] = f'attachment; filename=product_sales_{datetime.now().strftime("%Y%m%d")}.csv'
    response.headers['Content-Type'] = 'text/csv'
    
    return response

def generate_inventory_report_csv():
    """Generate current inventory status report"""
    
    from app.models.inventory import Inventory
    
    inventory_items = db.session.query(
        Product.name,
        Product.category,
        Product.cost_price,
        Product.selling_price,
        Inventory.quantity,
        Product.reorder_level
    ).join(Inventory).filter(Product.is_active == True).all()
    
    data = []
    for item in inventory_items:
        status = 'Out of Stock' if item.quantity == 0 else ('Low Stock' if item.quantity <= item.reorder_level else 'In Stock')
        data.append({
            'Product Name': item.name,
            'Category': item.category,
            'Cost Price': float(item.cost_price),
            'Selling Price': float(item.selling_price),
            'Current Stock': item.quantity,
            'Reorder Level': item.reorder_level,
            'Status': status
        })
    
    if not data:
        data = [{'Product Name': 'No data', 'Category': '', 'Cost Price': 0, 'Selling Price': 0, 'Current Stock': 0, 'Reorder Level': 0, 'Status': ''}]
    
    df = pd.DataFrame(data)
    
    # Generate CSV
    output = StringIO()
    df.to_csv(output, index=False)
    output.seek(0)
    
    response = make_response(output.getvalue())
    response.headers['Content-Disposition'] = f'attachment; filename=inventory_report_{datetime.now().strftime("%Y%m%d")}.csv'
    response.headers['Content-Type'] = 'text/csv'
    
    return response
