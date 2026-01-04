from app.extensions import db
from datetime import datetime


class Product(db.Model):
    __tablename__ = 'products'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    category = db.Column(db.String(100), nullable=False)
    
    # CURRENT PRICES (can change anytime - for future sales)
    cost_price = db.Column(db.Numeric(10, 2), nullable=False)
    selling_price = db.Column(db.Numeric(10, 2), nullable=False)
    
    reorder_level = db.Column(db.Integer, default=10)
    description = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    # Relationships
    inventory = db.relationship('Inventory', backref='product', uselist=False, cascade='all, delete-orphan')
    bill_items = db.relationship('BillItem', backref='product', lazy='dynamic')
    stock_adjustments = db.relationship('StockAdjustment', backref='product', lazy='dynamic')
    price_changes = db.relationship('PriceHistory', backref='price_product', lazy='dynamic', cascade='all, delete-orphan')
    approval_requests = db.relationship('StockApproval', backref='product_approval', lazy='dynamic')
    # REMOVED: purchases relationship - will query directly when needed
    
    @property
    def profit_margin(self):
        """Current profit margin (for display only)"""
        if self.selling_price and self.cost_price:
            return float(self.selling_price - self.cost_price)
        return 0
    
    @property
    def profit_percentage(self):
        """Current profit percentage (for display only)"""
        if self.cost_price and self.cost_price > 0:
            return round((self.profit_margin / float(self.cost_price)) * 100, 2)
        return 0
    
    @property
    def current_stock(self):
        """Get current stock quantity"""
        if self.inventory:
            return self.inventory.quantity
        return 0
    
    @property
    def pending_approvals(self):
        """Get pending approval requests for this product"""
        return self.approval_requests.filter_by(status='pending').all()
    
    def get_price_history(self):
        """Get price history for this product"""
        from app.models.price_history import PriceHistory
        return PriceHistory.query.filter_by(product_id=self.id).order_by(PriceHistory.changed_at.desc()).all()
    
    def get_purchases(self):
        """Get purchase history for this product"""
        from app.models.purchase import Purchase
        return Purchase.query.filter_by(product_id=self.id).order_by(Purchase.purchase_date.desc()).all()
    
    def update_prices(self, new_cost_price, new_selling_price, changed_by_user_id, reason=None):
        """
        Update product prices and create price history record
        """
        from app.models.price_history import PriceHistory
        
        # Only create history if prices actually changed
        if (float(self.cost_price) != float(new_cost_price) or 
            float(self.selling_price) != float(new_selling_price)):
            
            price_change = PriceHistory(
                product_id=self.id,
                old_cost_price=float(self.cost_price),
                old_selling_price=float(self.selling_price),
                new_cost_price=float(new_cost_price),
                new_selling_price=float(new_selling_price),
                changed_by=changed_by_user_id,
                reason=reason
            )
            db.session.add(price_change)
            
            # Update current prices
            self.cost_price = new_cost_price
            self.selling_price = new_selling_price
            self.updated_at = datetime.utcnow()
    
    def update_cost_price_weighted_average(self, new_purchase_qty, new_purchase_cost):
        """
        Update product cost price using Weighted Average Cost (WAC) method
        
        Formula: New Avg Cost = (Old Stock Value + New Purchase Value) / (Old Stock + New Stock)
        
        Example:
        - Current: 100 units @ ₹50 = ₹5,000
        - Purchase: 50 units @ ₹60 = ₹3,000
        - New Avg: (5000 + 3000) / (100 + 50) = ₹53.33
        
        This is industry-standard for handling varying purchase prices.
        """
        from app.models.inventory import Inventory
        
        inventory = Inventory.query.filter_by(product_id=self.id).first()
        current_stock = inventory.quantity if inventory else 0
        current_cost = float(self.cost_price)
        
        # Calculate current stock value
        current_stock_value = current_stock * current_cost
        
        # Calculate new purchase value
        new_purchase_value = new_purchase_qty * float(new_purchase_cost)
        
        # Calculate new total stock
        new_total_stock = current_stock + new_purchase_qty
        
        # Calculate weighted average cost
        if new_total_stock > 0:
            new_weighted_avg_cost = (current_stock_value + new_purchase_value) / new_total_stock
            
            # Update product cost price if it changed significantly
            old_cost = float(self.cost_price)
            if abs(old_cost - new_weighted_avg_cost) > 0.01:  # Only update if change > ₹0.01
                self.cost_price = round(new_weighted_avg_cost, 2)
                self.updated_at = datetime.utcnow()
                return True, old_cost, new_weighted_avg_cost
        
        return False, current_cost, current_cost
    
    def __repr__(self):
        return f'<Product {self.name}>'
