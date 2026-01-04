from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from app.extensions import db
from app.models.product import Product
from app.models.inventory import Inventory
from app.models.bill import Bill
from app.models.bill_item import BillItem
from app.models.activity_log import ActivityLog
from datetime import datetime
from decimal import Decimal


billing_bp = Blueprint('billing', __name__, url_prefix='/billing')


@billing_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create_bill():
    if request.method == 'POST':
        data = request.get_json()
        
        items = data.get('items', [])
        payment_method = data.get('payment_method', 'cash')
        
        if not items:
            return jsonify({'success': False, 'message': 'No items in bill'}), 400
        
        try:
            # Generate bill number
            bill_number = f"BILL-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
            
            # Calculate totals
            total_amount = Decimal('0.00')
            total_cost = Decimal('0.00')
            
            # Create bill
            bill = Bill(
                bill_number=bill_number,
                created_by=current_user.id,
                total_amount=0,
                total_cost=0,
                profit=0,
                payment_method=payment_method
            )
            db.session.add(bill)
            db.session.flush()
            
            # Process items
            for item in items:
                product = Product.query.get(item['product_id'])
                if not product:
                    db.session.rollback()
                    return jsonify({'success': False, 'message': f'Product not found'}), 400
                
                inventory = Inventory.query.filter_by(product_id=product.id).first()
                
                # Check stock
                if not inventory or inventory.quantity < item['quantity']:
                    db.session.rollback()
                    return jsonify({
                        'success': False, 
                        'message': f'Insufficient stock for {product.name}'
                    }), 400
                
                quantity = int(item['quantity'])
                
                # ⭐ CRITICAL: Copy CURRENT prices at time of sale
                # These prices are LOCKED and will never change
                unit_price = product.selling_price  # Price at THIS moment
                unit_cost = product.cost_price      # Cost at THIS moment
                subtotal = unit_price * quantity
                
                # Create bill item with HISTORICAL prices
                bill_item = BillItem(
                    bill_id=bill.id,
                    product_id=product.id,
                    quantity=quantity,
                    unit_price=unit_price,      # LOCKED at sale time
                    unit_cost=unit_cost,        # LOCKED at sale time
                    subtotal=subtotal
                )
                db.session.add(bill_item)
                
                # Update inventory (reduce stock)
                inventory.quantity -= quantity
                
                # Accumulate totals
                total_amount += subtotal
                total_cost += (unit_cost * quantity)
            
            # Update bill totals
            bill.total_amount = total_amount
            bill.total_cost = total_cost
            bill.profit = total_amount - total_cost  # Pure profit at time of sale
            
            # Log activity
            log = ActivityLog(
                user_id=current_user.id,
                action=f'Created bill: {bill_number}',
                entity_type='bill',
                entity_id=bill.id,
                details=f'Total: ₹{total_amount}, Profit: ₹{bill.profit}',
                ip_address=request.remote_addr
            )
            db.session.add(log)
            
            db.session.commit()
            
            return jsonify({
                'success': True, 
                'message': 'Bill created successfully',
                'bill_number': bill_number,
                'bill_id': bill.id,
                'total_amount': float(total_amount),
                'profit': float(bill.profit)
            })
            
        except Exception as e:
            db.session.rollback()
            return jsonify({'success': False, 'message': str(e)}), 500
    
    # GET request - show billing form
    products = Product.query.filter_by(is_active=True).all()
    return render_template('billing/create.html', products=products)


@billing_bp.route('/history')
@login_required
def bill_history():
    page = request.args.get('page', 1, type=int)
    
    if current_user.is_owner():
        bills = Bill.query.order_by(Bill.created_at.desc()).paginate(
            page=page, per_page=20, error_out=False
        )
    else:
        bills = Bill.query.filter_by(created_by=current_user.id).order_by(
            Bill.created_at.desc()
        ).paginate(page=page, per_page=20, error_out=False)
    
    return render_template('billing/history.html', bills=bills)


@billing_bp.route('/view/<int:bill_id>')
@login_required
def view_bill(bill_id):
    bill = Bill.query.get_or_404(bill_id)
    
    # Check permission
    if not current_user.is_owner() and bill.created_by != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('billing.bill_history'))
    
    # Get items - FIXED: Use correct relationship method
    items = bill.items.all()  # bill.items is lazy='dynamic' so we need .all()
    
    return render_template('billing/view.html', bill=bill, items=items)


@billing_bp.route('/api/products')
@login_required
def get_products():
    """API endpoint to get products with current prices for billing"""
    products = Product.query.filter_by(is_active=True).all()
    
    products_data = []
    for product in products:
        products_data.append({
            'id': product.id,
            'name': product.name,
            'category': product.category,
            'selling_price': float(product.selling_price),
            'cost_price': float(product.cost_price),
            'current_stock': product.current_stock,
            'profit_margin': product.profit_margin
        })
    
    return jsonify(products_data)


@billing_bp.route('/delete/<int:bill_id>', methods=['POST'])
@login_required
def delete_bill(bill_id):
    """Delete bill (owner only) - MUST restore inventory"""
    if not current_user.is_owner():
        flash('Only owners can delete bills.', 'danger')
        return redirect(url_for('billing.bill_history'))
    
    bill = Bill.query.get_or_404(bill_id)
    
    try:
        # Restore inventory for each item - FIXED: Use correct relationship method
        for item in bill.items.all():  # Added .all() because items is lazy='dynamic'
            inventory = Inventory.query.filter_by(product_id=item.product_id).first()
            if inventory:
                inventory.quantity += item.quantity
        
        # Log activity before deleting
        log = ActivityLog(
            user_id=current_user.id,
            action=f'Deleted bill: {bill.bill_number}',
            entity_type='bill',
            entity_id=bill.id,
            details=f'Total: ₹{bill.total_amount}, Items restored to inventory',
            ip_address=request.remote_addr
        )
        db.session.add(log)
        
        # Delete bill (cascade will delete items)
        db.session.delete(bill)
        db.session.commit()
        
        flash('Bill deleted successfully and stock restored.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting bill: {str(e)}', 'danger')
    
    return redirect(url_for('billing.bill_history'))


@billing_bp.route('/print/<int:bill_id>')
@login_required
def print_bill(bill_id):
    """Print view for bill"""
    bill = Bill.query.get_or_404(bill_id)
    
    # Check permission
    if not current_user.is_owner() and bill.created_by != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('billing.bill_history'))
    
    items = bill.items.all()
    
    return render_template('billing/print.html', bill=bill, items=items)
