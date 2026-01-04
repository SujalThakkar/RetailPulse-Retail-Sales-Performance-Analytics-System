from app.extensions import db
from datetime import datetime


class BillItem(db.Model):
    """
    Individual items in a bill with HISTORICAL PRICES
    CRITICAL: Stores prices at time of sale to ensure accurate profit tracking
    """
    __tablename__ = 'bill_items'
    
    id = db.Column(db.Integer, primary_key=True)
    bill_id = db.Column(db.Integer, db.ForeignKey('bills.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    
    # HISTORICAL PRICES - Locked at time of sale
    # These NEVER change even if product prices change later
    unit_cost = db.Column(db.Numeric(10, 2), nullable=False)  # Cost price at sale time
    unit_price = db.Column(db.Numeric(10, 2), nullable=False)  # Selling price at sale time
    
    # CALCULATED VALUES - Based on historical prices
    subtotal = db.Column(db.Numeric(10, 2), nullable=False)  # unit_price * quantity
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships - REMOVED backref='bill' since Bill already defines it
    # Access via parent_bill instead
    
    @property
    def profit_per_unit(self):
        """
        Calculate profit per unit using HISTORICAL prices
        This ensures profit is calculated based on prices at time of sale
        """
        return float(self.unit_price - self.unit_cost)
    
    @property
    def total_profit(self):
        """
        Calculate total profit for this line item
        PURE PROFIT: Based only on historical prices, unaffected by future changes
        """
        return self.profit_per_unit * self.quantity
    
    @property
    def total_cost(self):
        """Total cost for this line item"""
        return float(self.unit_cost * self.quantity)
    
    @property
    def profit_margin_percentage(self):
        """Profit margin percentage for this item"""
        if self.unit_cost > 0:
            return round((self.profit_per_unit / float(self.unit_cost)) * 100, 2)
        return 0
    
    def __repr__(self):
        return f'<BillItem Bill:{self.bill_id} Product:{self.product_id}>'
