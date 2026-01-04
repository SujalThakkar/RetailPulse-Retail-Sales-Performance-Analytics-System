from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from app.extensions import db
from app.models.product import Product
from app.models.inventory import Inventory
from app.models.activity_log import ActivityLog
from app.utils.decorators import owner_required
from app.utils.validators import validate_product_data
from decimal import Decimal


products_bp = Blueprint('products', __name__, url_prefix='/products')


@products_bp.route('/')
@login_required
def list_products():
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '')
    category = request.args.get('category', '')
    
    query = Product.query.filter_by(is_active=True)
    
    if search:
        query = query.filter(Product.name.ilike(f'%{search}%'))
    
    if category:
        query = query.filter_by(category=category)
    
    products = query.order_by(Product.name).paginate(
        page=page, per_page=20, error_out=False
    )
    
    # Get all categories for filter
    categories = db.session.query(Product.category).distinct().all()
    categories = [c[0] for c in categories]
    
    return render_template('products/list.html', 
                         products=products, 
                         categories=categories,
                         search=search,
                         selected_category=category)


@products_bp.route('/add', methods=['GET', 'POST'])
@login_required
@owner_required
def add_product():
    if request.method == 'POST':
        data = request.form.to_dict()
        
        # Validate
        errors = validate_product_data(data)
        if errors:
            for error in errors:
                flash(error, 'danger')
            return redirect(url_for('products.add_product'))
        
        try:
            # Create product with both cost and selling price
            product = Product(
                name=data['name'],
                category=data['category'],
                cost_price=Decimal(data['cost_price']),  # Cost price from supplier
                selling_price=Decimal(data['selling_price']),  # Selling price to customer
                reorder_level=int(data.get('reorder_level', 10)),
                description=data.get('description', '')
            )
            
            db.session.add(product)
            db.session.flush()
            
            # Create inventory entry
            initial_stock = int(data.get('initial_stock', 0))
            inventory = Inventory(product_id=product.id, quantity=initial_stock)
            db.session.add(inventory)
            
            # Log activity with price details
            profit_margin = float(product.selling_price) - float(product.cost_price)
            log = ActivityLog(
                user_id=current_user.id,
                action=f'Added new product: {product.name}',
                entity_type='product',
                entity_id=product.id,
                details=f'Cost: ₹{product.cost_price}, Selling: ₹{product.selling_price}, Profit: ₹{profit_margin:.2f}, Stock: {initial_stock}',
                ip_address=request.remote_addr
            )
            db.session.add(log)
            
            db.session.commit()
            
            flash(f'Product "{product.name}" added successfully with {product.profit_percentage}% profit margin!', 'success')
            return redirect(url_for('products.list_products'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error adding product: {str(e)}', 'danger')
            return redirect(url_for('products.add_product'))
    
    return render_template('products/add.html')


@products_bp.route('/edit/<int:product_id>', methods=['GET', 'POST'])
@login_required
@owner_required
def edit_product(product_id):
    product = Product.query.get_or_404(product_id)
    
    if request.method == 'POST':
        data = request.form.to_dict()
        
        # Validate
        errors = validate_product_data(data)
        if errors:
            for error in errors:
                flash(error, 'danger')
            return redirect(url_for('products.edit_product', product_id=product_id))
        
        try:
            # Get new prices
            new_cost_price = Decimal(data['cost_price'])
            new_selling_price = Decimal(data['selling_price'])
            price_change_reason = data.get('price_change_reason', '').strip()
            
            # Check if prices changed
            prices_changed = (
                float(product.cost_price) != float(new_cost_price) or 
                float(product.selling_price) != float(new_selling_price)
            )
            
            # Update prices with history tracking
            if prices_changed:
                product.update_prices(
                    new_cost_price=new_cost_price,
                    new_selling_price=new_selling_price,
                    changed_by_user_id=current_user.id,
                    reason=price_change_reason or 'Manual price update'
                )
            else:
                # Update prices directly if no change (to handle other updates)
                product.cost_price = new_cost_price
                product.selling_price = new_selling_price
            
            # Update other fields
            product.name = data['name']
            product.category = data['category']
            product.reorder_level = int(data.get('reorder_level', 10))
            product.description = data.get('description', '')
            
            # Log activity
            log = ActivityLog(
                user_id=current_user.id,
                action=f'Updated product: {product.name}',
                entity_type='product',
                entity_id=product.id,
                details=f'Cost: ₹{new_cost_price}, Selling: ₹{new_selling_price}, Profit Margin: {product.profit_percentage}%',
                ip_address=request.remote_addr
            )
            db.session.add(log)
            
            db.session.commit()
            
            if prices_changed:
                flash(f'Product "{product.name}" updated! Price change recorded in history.', 'success')
            else:
                flash(f'Product "{product.name}" updated successfully!', 'success')
            
            return redirect(url_for('products.list_products'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating product: {str(e)}', 'danger')
            return redirect(url_for('products.edit_product', product_id=product_id))
    
    return render_template('products/edit.html', product=product)


@products_bp.route('/delete/<int:product_id>', methods=['POST'])
@login_required
@owner_required
def delete_product(product_id):
    product = Product.query.get_or_404(product_id)
    
    # Soft delete
    product.is_active = False
    
    # Log activity
    log = ActivityLog(
        user_id=current_user.id,
        action=f'Deleted product: {product.name}',
        entity_type='product',
        entity_id=product.id,
        details=f'Cost: ₹{product.cost_price}, Selling: ₹{product.selling_price}',
        ip_address=request.remote_addr
    )
    db.session.add(log)
    
    db.session.commit()
    
    flash(f'Product "{product.name}" deleted successfully!', 'success')
    return redirect(url_for('products.list_products'))


@products_bp.route('/view/<int:product_id>')
@login_required
def view_product(product_id):
    """View product details with price history"""
    product = Product.query.get_or_404(product_id)
    price_history = product.get_price_history()
    
    return render_template('products/view.html', 
                         product=product, 
                         price_history=price_history)


@products_bp.route('/api/search')
@login_required
def api_search():
    """API endpoint for product search (used in billing)"""
    query = request.args.get('q', '').strip()
    
    if len(query) < 1:
        return jsonify([])
    
    products = Product.query.filter(
        Product.is_active == True,
        Product.name.ilike(f'%{query}%')
    ).limit(10).all()
    
    results = []
    for product in products:
        inventory = Inventory.query.filter_by(product_id=product.id).first()
        results.append({
            'id': product.id,
            'name': product.name,
            'category': product.category,
            'price': float(product.selling_price),  # Selling price (for customer)
            'cost': float(product.cost_price),  # Cost price (what we paid)
            'stock': inventory.quantity if inventory else 0,
            'profit_margin': product.profit_margin,
            'profit_percentage': product.profit_percentage
        })
    
    return jsonify(results)


@products_bp.route('/api/details/<int:product_id>')
@login_required
def api_product_details(product_id):
    """API endpoint to get full product details"""
    product = Product.query.get_or_404(product_id)
    inventory = Inventory.query.filter_by(product_id=product.id).first()
    
    return jsonify({
        'id': product.id,
        'name': product.name,
        'category': product.category,
        'cost_price': float(product.cost_price),
        'selling_price': float(product.selling_price),
        'profit_margin': product.profit_margin,
        'profit_percentage': product.profit_percentage,
        'current_stock': inventory.quantity if inventory else 0,
        'reorder_level': product.reorder_level,
        'description': product.description
    })
