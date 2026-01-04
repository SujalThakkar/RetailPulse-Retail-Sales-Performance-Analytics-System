from app.extensions import db
from datetime import datetime

class StockAdjustment(db.Model):
    __tablename__ = 'stock_adjustments'
    
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    adjusted_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    old_quantity = db.Column(db.Integer, nullable=False)
    new_quantity = db.Column(db.Integer, nullable=False)
    adjustment_type = db.Column(db.Enum('addition', 'reduction', 'correction'), nullable=False)
    reason = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    @property
    def difference(self):
        return self.new_quantity - self.old_quantity
    
    def __repr__(self):
        return f'<StockAdjustment Product:{self.product_id} Diff:{self.difference}>'
