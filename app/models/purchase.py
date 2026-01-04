from app.extensions import db
from datetime import datetime


class Purchase(db.Model):
    """
    Track each stock purchase with its specific cost price
    Critical for accurate profit calculation when purchase prices vary
    """
    __tablename__ = 'purchases'
    
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    
    # Cost price for THIS specific purchase
    cost_price_at_purchase = db.Column(db.Numeric(10, 2), nullable=False)
    
    # Total cost for this purchase
    total_cost = db.Column(db.Numeric(10, 2), nullable=False)
    
    supplier_name = db.Column(db.String(200))
    invoice_number = db.Column(db.String(100))
    purchase_date = db.Column(db.DateTime, default=datetime.utcnow)
    purchased_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    notes = db.Column(db.Text)
    
    # Relationships
    product = db.relationship('Product', backref='product_purchases')
    purchaser = db.relationship('User', backref='my_purchases')
    
    def __init__(self, **kwargs):
        super(Purchase, self).__init__(**kwargs)
        # Auto-calculate total cost
        if self.quantity and self.cost_price_at_purchase:
            self.total_cost = self.quantity * self.cost_price_at_purchase
    
    @property
    def unit_cost(self):
        """Cost per unit"""
        return float(self.cost_price_at_purchase)
    
    def __repr__(self):
        return f'<Purchase {self.id} Product:{self.product_id} Qty:{self.quantity}>'
