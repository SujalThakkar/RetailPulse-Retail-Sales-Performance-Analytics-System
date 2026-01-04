from app.extensions import db
from datetime import datetime


class StockApproval(db.Model):
    """
    Stock adjustment approval requests
    Used when employees request adjustments that exceed their limit
    """
    __tablename__ = 'stock_approvals'
    
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    requested_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    old_quantity = db.Column(db.Integer, nullable=False)
    new_quantity = db.Column(db.Integer, nullable=False)
    adjustment_amount = db.Column(db.Integer, nullable=False)
    
    reason = db.Column(db.String(500), nullable=False)
    status = db.Column(db.String(20), default='pending')  # pending, approved, rejected
    
    approved_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    reviewed_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships - REMOVED backref='product' to avoid conflict
    product = db.relationship('Product')
    requester = db.relationship('User', foreign_keys=[requested_by], backref='stock_requests')
    approver = db.relationship('User', foreign_keys=[approved_by], backref='approved_requests')
    
    def __init__(self, **kwargs):
        super(StockApproval, self).__init__(**kwargs)
        # Auto-calculate adjustment amount
        if self.old_quantity is not None and self.new_quantity is not None:
            self.adjustment_amount = abs(self.new_quantity - self.old_quantity)
    
    def __repr__(self):
        return f'<StockApproval {self.id} Product:{self.product_id} Status:{self.status}>'
