from app.extensions import db
from datetime import datetime


class PriceHistory(db.Model):
    """
    Tracks all price changes for products
    Critical for audit trail and understanding historical profit calculations
    """
    __tablename__ = 'price_history'
    
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    
    # Old prices (before change)
    old_cost_price = db.Column(db.Numeric(10, 2), nullable=False)
    old_selling_price = db.Column(db.Numeric(10, 2), nullable=False)
    
    # New prices (after change)
    new_cost_price = db.Column(db.Numeric(10, 2), nullable=False)
    new_selling_price = db.Column(db.Numeric(10, 2), nullable=False)
    
    changed_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    reason = db.Column(db.String(200))
    changed_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships - REMOVED backref to avoid conflict
    product = db.relationship('Product')
    changed_by_user = db.relationship('User', backref='my_price_changes')
    
    @property
    def cost_price_change(self):
        """Calculate cost price change"""
        return float(self.new_cost_price - self.old_cost_price)
    
    @property
    def selling_price_change(self):
        """Calculate selling price change"""
        return float(self.new_selling_price - self.old_selling_price)
    
    def __repr__(self):
        return f'<PriceHistory Product:{self.product_id} at {self.changed_at}>'
