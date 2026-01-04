from datetime import datetime, timedelta
from app.models.product import Product
from app.models.inventory import Inventory
from app.models.bill_item import BillItem
from app.models.bill import Bill
from app.extensions import db

def calculate_reorder_recommendations(days=30):
    """Calculate reorder recommendations based on sales trends"""
    recommendations = []
    
    date_threshold = datetime.utcnow() - timedelta(days=days)
    
    products = Product.query.filter_by(is_active=True).all()
    
    for product in products:
        # Calculate total units sold in the period
        total_sold = db.session.query(db.func.sum(BillItem.quantity)).join(Bill).filter(
            BillItem.product_id == product.id,
            Bill.created_at >= date_threshold
        ).scalar() or 0
        
        # Calculate average daily sales
        avg_daily_sales = total_sold / days if days > 0 else 0
        
        # Get current stock
        inventory = Inventory.query.filter_by(product_id=product.id).first()
        current_stock = inventory.quantity if inventory else 0
        
        # Calculate days until stockout
        days_until_stockout = (current_stock / avg_daily_sales) if avg_daily_sales > 0 else float('inf')
        
        # Recommend reorder if below reorder level or will run out in 7 days
        if current_stock <= product.reorder_level or (days_until_stockout < 7 and days_until_stockout != float('inf')):
            recommendations.append({
                'product': product,
                'current_stock': current_stock,
                'avg_daily_sales': round(avg_daily_sales, 2),
                'days_until_stockout': round(days_until_stockout, 1) if days_until_stockout != float('inf') else 'N/A',
                'reorder_level': product.reorder_level,
                'suggested_order': max(product.reorder_level * 2, int(avg_daily_sales * 14))
            })
    
    return recommendations

def calculate_profit_margin(cost_price, selling_price):
    """Calculate profit margin percentage"""
    if cost_price and cost_price > 0:
        profit = selling_price - cost_price
        return round((profit / cost_price) * 100, 2)
    return 0
