from app.extensions import db
from datetime import datetime

class Sale(db.Model):
    __tablename__ = 'sales'
    
    id = db.Column(db.Integer, primary_key=True)
    bill_number = db.Column(db.String(50), unique=True, nullable=False)
    customer_name = db.Column(db.String(100))
    customer_phone = db.Column(db.String(15))
    total_amount = db.Column(db.Float, nullable=False)
    discount = db.Column(db.Float, default=0)
    final_amount = db.Column(db.Float, nullable=False)
    payment_method = db.Column(db.String(20), default='cash')
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    items = db.relationship('SaleItem', backref='sale', lazy=True, cascade='all, delete-orphan')
    created_by_user = db.relationship('User', backref='sales')


class SaleItem(db.Model):
    __tablename__ = 'sale_items'
    
    id = db.Column(db.Integer, primary_key=True)
    sale_id = db.Column(db.Integer, db.ForeignKey('sales.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    
    # HISTORICAL PRICES (stored at time of sale)
    cost_price_at_sale = db.Column(db.Float, nullable=False)
    selling_price_at_sale = db.Column(db.Float, nullable=False)
    
    # CALCULATED PROFIT (locked at time of sale)
    profit_per_unit = db.Column(db.Float, nullable=False)
    total_profit = db.Column(db.Float, nullable=False)
    
    subtotal = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    product = db.relationship('Product', backref='sale_items')
    
    def calculate_profit(self):
        """Calculate profit based on historical prices"""
        self.profit_per_unit = self.selling_price_at_sale - self.cost_price_at_sale
        self.total_profit = self.profit_per_unit * self.quantity
