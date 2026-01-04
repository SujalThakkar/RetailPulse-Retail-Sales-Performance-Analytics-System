from app.extensions import db
from datetime import datetime


class Bill(db.Model):
    __tablename__ = 'bills'
    
    id = db.Column(db.Integer, primary_key=True)
    bill_number = db.Column(db.String(50), unique=True, nullable=False)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    total_amount = db.Column(db.Numeric(10, 2), nullable=False)
    total_cost = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    profit = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    payment_method = db.Column(db.String(20), default='cash')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships - REMOVED backref='bills' to avoid conflict with User model
    items = db.relationship('BillItem', backref='parent_bill', lazy='dynamic', cascade='all, delete-orphan')
    creator = db.relationship('User')  # No backref - User already has 'bills' relationship
    
    @property
    def total_items(self):
        """Get total number of items in this bill"""
        return sum(item.quantity for item in self.items.all())
    
    @property
    def profit_percentage(self):
        """Calculate profit percentage"""
        if self.total_cost > 0:
            return round((float(self.profit) / float(self.total_cost)) * 100, 2)
        return 0
    
    def __repr__(self):
        return f'<Bill {self.bill_number}>'
