from flask import Blueprint, jsonify, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app.extensions import db
from app.models.product import Product
from app.models.inventory import Inventory
from app.models.stock_adjustment import StockAdjustment
from app.models.activity_log import ActivityLog
from app.models.purchase import Purchase  # ADD THIS
from app.models.stock_approval import StockApproval  # ADD THIS
from app.utils.decorators import owner_required
from app.utils.validators import validate_stock_adjustment
from decimal import Decimal  # ADD THIS
import os
from werkzeug.utils import secure_filename
from flask import current_app
from datetime import datetime

inventory_bp = Blueprint('inventory', __name__, url_prefix='/inventory')

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@inventory_bp.route('/')
@login_required
def view_inventory():
    page = request.args.get('page', 1, type=int)
    filter_type = request.args.get('filter', 'all')
    
    query = db.session.query(Product, Inventory).join(
        Inventory, Product.id == Inventory.product_id
    ).filter(Product.is_active == True)
    
    if filter_type == 'low':
        query = query.filter(Inventory.quantity <= Product.reorder_level)
    elif filter_type == 'out':
        query = query.filter(Inventory.quantity == 0)
    
    inventory_items = query.order_by(Product.name).paginate(
        page=page, per_page=20, error_out=False
    )
    
    # Count statistics
    total_products = Product.query.filter_by(is_active=True).count()
    low_stock_count = db.session.query(Product).join(Inventory).filter(
        Product.is_active == True,
        Inventory.quantity <= Product.reorder_level
    ).count()
    out_of_stock_count = db.session.query(Product).join(Inventory).filter(
        Product.is_active == True,
        Inventory.quantity == 0
    ).count()
    
    return render_template('inventory/view.html',
                         inventory_items=inventory_items,
                         filter_type=filter_type,
                         total_products=total_products,
                         low_stock_count=low_stock_count,
                         out_of_stock_count=out_of_stock_count)


@inventory_bp.route('/adjust/<int:product_id>', methods=['GET', 'POST'])
@login_required
def adjust_stock(product_id):
    product = Product.query.get_or_404(product_id)
    inventory = Inventory.query.filter_by(product_id=product_id).first()
    
    if not inventory:
        inventory = Inventory(product_id=product_id, quantity=0)
        db.session.add(inventory)
        db.session.commit()
    
    if request.method == 'POST':
        # DEBUG
        print("=== STOCK ADJUSTMENT DEBUG ===")
        print(f"Raw form data: {dict(request.form)}")
        print(f"Content-Type: {request.content_type}")
        
        adjustment_type = request.form.get('adjustment_type', '').strip()
        quantity_str = request.form.get('quantity', '0').strip()
        reason = request.form.get('reason', '').strip()
        
        print(f"adjustment_type: '{adjustment_type}'")
        print(f"quantity (string): '{quantity_str}'")
        print(f"reason: '{reason}'")
        
        try:
            quantity = int(quantity_str)
            print(f"quantity (int): {quantity}")
        except ValueError:
            print(f"ERROR: Cannot convert '{quantity_str}' to int")
            quantity = 0
        
        print("==============================")
        
        if quantity <= 0:
            flash('Quantity must be greater than 0', 'danger')
            return redirect(url_for('inventory.adjust_stock', product_id=product_id))
        
        if not adjustment_type:
            flash('Please select adjustment type', 'danger')
            return redirect(url_for('inventory.adjust_stock', product_id=product_id))
        
        old_quantity = inventory.quantity
        
        if adjustment_type == 'addition':
            new_quantity = old_quantity + quantity
        elif adjustment_type == 'removal':
            new_quantity = old_quantity - quantity
            if new_quantity < 0:
                flash(f'Cannot remove {quantity} units. Current stock is only {old_quantity} units.', 'danger')
                return redirect(url_for('inventory.adjust_stock', product_id=product_id))
        else:
            flash('Invalid adjustment type', 'danger')
            return redirect(url_for('inventory.adjust_stock', product_id=product_id))
        
        # APPROVAL CHECK: ALL employee adjustments require approval
        if not current_user.is_owner():
            try:
                from app.models.stock_approval import StockApproval
                
                approval = StockApproval(
                    product_id=product_id,
                    requested_by=current_user.id,
                    old_quantity=old_quantity,
                    new_quantity=new_quantity,
                    reason=reason or f'Stock {adjustment_type}: {quantity} units'
                )
                db.session.add(approval)
                
                log = ActivityLog(
                    user_id=current_user.id,
                    action=f'Stock adjustment approval requested: {product.name}',
                    entity_type='approval',
                    entity_id=0,
                    details=f'Type: {adjustment_type}, Quantity: {quantity}, {old_quantity} → {new_quantity}',
                    ip_address=request.remote_addr
                )
                db.session.add(log)
                
                db.session.commit()
                
                flash(f'✅ Approval request submitted! Your stock {adjustment_type} of {quantity} units for "{product.name}" has been sent to the owner.', 'success')
                return redirect(url_for('inventory.view_inventory'))
                
            except Exception as e:
                db.session.rollback()
                import traceback
                traceback.print_exc()
                flash(f'Error creating approval request: {str(e)}', 'danger')
                return redirect(url_for('inventory.adjust_stock', product_id=product_id))
        
        # Owner - apply directly
        try:
            inventory.quantity = new_quantity
            
            adjustment = StockAdjustment(
                product_id=product_id,
                adjusted_by=current_user.id,
                old_quantity=old_quantity,
                new_quantity=new_quantity,
                adjustment_type=adjustment_type,
                reason=reason
            )
            db.session.add(adjustment)
            
            log = ActivityLog(
                user_id=current_user.id,
                action=f'Stock adjustment: {product.name}',
                entity_type='inventory',
                entity_id=inventory.id,
                details=f'[Owner] {adjustment_type.title()}: {quantity} units. {old_quantity} → {new_quantity}. Reason: {reason or "N/A"}',
                ip_address=request.remote_addr
            )
            db.session.add(log)
            
            db.session.commit()
            flash(f'✅ Stock adjusted successfully for {product.name}', 'success')
            return redirect(url_for('inventory.view_inventory'))
            
        except Exception as e:
            db.session.rollback()
            import traceback
            traceback.print_exc()
            flash(f'Error adjusting stock: {str(e)}', 'danger')
    
    return render_template('inventory/adjust.html', product=product, inventory=inventory)

@inventory_bp.route('/bulk-add', methods=['GET', 'POST'])
@login_required
def bulk_add_stock():
    if request.method == 'POST':
        from app.models.purchase import Purchase
        from app.models.stock_approval import StockApproval
        from app.models.stock_adjustment import StockAdjustment
        from app.models.activity_log import ActivityLog
        from decimal import Decimal
        
        data = request.get_json()
        
        items = data.get('items', [])
        supplier_name = data.get('supplier_name', '')
        invoice_number = data.get('invoice_number', '')
        
        if not items:
            return jsonify({'success': False, 'message': 'No items provided'}), 400
        
        total_quantity = sum(int(item.get('quantity', 0)) for item in items)
        
        # APPROVAL SYSTEM: ALL employee bulk adds require approval (no limit)
        if not current_user.is_owner():
            print(f"Employee detected. Creating approval request for {total_quantity} units...")
            try:
                approval_ids = []
                for item in items:
                    product_id = item['product_id']
                    quantity = int(item['quantity'])
                    cost_price = item.get('cost_price', 0)
                    
                    product = Product.query.get(product_id)
                    if not product:
                        continue
                    
                    inventory = Inventory.query.filter_by(product_id=product_id).first()
                    old_quantity = inventory.quantity if inventory else 0
                    new_quantity = old_quantity + quantity
                    
                    approval = StockApproval(
                        product_id=product_id,
                        requested_by=current_user.id,
                        old_quantity=old_quantity,
                        new_quantity=new_quantity,
                        reason=f'Bulk purchase request: +{quantity} units @ ₹{cost_price} (Supplier: {supplier_name or "N/A"}, Invoice: {invoice_number or "N/A"})'
                    )
                    db.session.add(approval)
                    approval_ids.append(product.name)
                
                log = ActivityLog(
                    user_id=current_user.id,
                    action=f'Bulk stock approval request submitted',
                    entity_type='approval',
                    entity_id=0,
                    details=f'Requested {total_quantity} units across {len(items)} products. Awaiting owner approval.',
                    ip_address=request.remote_addr
                )
                db.session.add(log)
                
                db.session.commit()
                
                return jsonify({
                    'success': True, 
                    'message': f'✅ APPROVAL REQUEST SUBMITTED\n\nYour bulk purchase request for {total_quantity} units has been sent to the owner.\n\nProducts: {", ".join(approval_ids[:3])}{"..." if len(approval_ids) > 3 else ""}\n\nYou will be notified once approved.',
                    'requires_approval': True
                })
                
            except Exception as e:
                db.session.rollback()
                import traceback
                traceback.print_exc()
                return jsonify({'success': False, 'message': f'Error creating approval request: {str(e)}'}), 500
        
        # Owner - apply immediately
        print("Owner detected. Applying stock changes directly...")
        try:
            updated_count = 0
            
            for item in items:
                product_id = item['product_id']
                quantity = int(item['quantity'])
                purchase_cost = Decimal(str(item.get('cost_price', 0)))
                
                if quantity <= 0:
                    continue
                
                product = Product.query.get(product_id)
                if not product:
                    continue
                
                inventory = Inventory.query.filter_by(product_id=product_id).first()
                if not inventory:
                    inventory = Inventory(product_id=product_id, quantity=0)
                    db.session.add(inventory)
                    db.session.flush()
                
                old_quantity = inventory.quantity
                
                purchase = Purchase(
                    product_id=product_id,
                    quantity=quantity,
                    cost_price_at_purchase=purchase_cost,
                    supplier_name=supplier_name,
                    invoice_number=invoice_number,
                    purchased_by=current_user.id,
                    notes=f'Bulk purchase entry'
                )
                db.session.add(purchase)
                
                inventory.quantity += quantity
                
                cost_updated, old_avg, new_avg = product.update_cost_price_weighted_average(
                    quantity, purchase_cost
                )
                
                adjustment = StockAdjustment(
                    product_id=product_id,
                    adjusted_by=current_user.id,
                    old_quantity=old_quantity,
                    new_quantity=inventory.quantity,
                    adjustment_type='addition',
                    reason=f'Purchase: {quantity} units @ ₹{purchase_cost}'
                )
                db.session.add(adjustment)
                
                if cost_updated:
                    detail_msg = f'[Owner] Added {quantity} units @ ₹{purchase_cost}. Avg cost: ₹{old_avg:.2f} → ₹{new_avg:.2f}'
                else:
                    detail_msg = f'[Owner] Added {quantity} units @ ₹{purchase_cost}'
                
                log = ActivityLog(
                    user_id=current_user.id,
                    action=f'Stock purchase: {product.name}',
                    entity_type='inventory',
                    entity_id=inventory.id,
                    details=detail_msg,
                    ip_address=request.remote_addr
                )
                db.session.add(log)
                
                updated_count += 1
            
            db.session.commit()
            
            return jsonify({
                'success': True, 
                'message': f'✅ Purchase recorded successfully! {updated_count} product(s) updated.'
            })
            
        except Exception as e:
            db.session.rollback()
            import traceback
            traceback.print_exc()
            return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500
    
    # GET request
    products_query = db.session.query(Product, Inventory).outerjoin(
        Inventory, Product.id == Inventory.product_id
    ).filter(Product.is_active == True).order_by(Product.name).all()
    
    products = []
    for product, inventory in products_query:
        products.append({
            'id': product.id,
            'name': product.name,
            'category': product.category,
            'current_cost_price': float(product.cost_price),
            'selling_price': float(product.selling_price),
            'inventory': {
                'quantity': inventory.quantity if inventory else 0
            }
        })
    
    return render_template('inventory/bulk_add.html', products=products)

@inventory_bp.route('/ocr-upload', methods=['GET', 'POST'])
@login_required
@owner_required
def ocr_upload():
    filepath = None
    
    if request.method == 'POST':
        if 'bill_image' not in request.files:
            flash('No file uploaded', 'danger')
            return redirect(url_for('inventory.ocr_upload'))
        
        file = request.files['bill_image']
        
        if file.filename == '':
            flash('No file selected', 'danger')
            return redirect(url_for('inventory.ocr_upload'))
        
        if file and allowed_file(file.filename):
            try:
                from app.services.ocr_service import (
                    extract_text_from_image,
                    parse_bill_text,
                    match_products_with_database
                )
                
                # Save uploaded file temporarily
                filename = secure_filename(file.filename)
                upload_folder = os.path.join(current_app.root_path, 'static', 'uploads')
                os.makedirs(upload_folder, exist_ok=True)
                filepath = os.path.join(upload_folder, filename)
                file.save(filepath)
                
                # Check if PDF
                if filename.lower().endswith('.pdf'):
                    flash('PDF files are not supported yet. Please upload an image (PNG/JPG).', 'warning')
                    try:
                        os.remove(filepath)
                    except:
                        pass
                    return redirect(url_for('inventory.ocr_upload'))
                
                # Extract text using OCR
                extracted_text = extract_text_from_image(filepath)
                
                # Parse products from text
                extracted_products = parse_bill_text(extracted_text)
                
                # Clean up uploaded file before checking results
                try:
                    os.remove(filepath)
                    filepath = None
                except Exception as e:
                    print(f"Warning: Could not delete file: {e}")
                
                # Check if no products found - show debug info
                if not extracted_products:
                    return render_template('inventory/ocr_review.html',
                                         matched=[],
                                         unmatched=[],
                                         extracted_text=extracted_text,
                                         debug_mode=True)
                
                # Match with database products
                all_products = Product.query.filter_by(is_active=True).all()
                matched, unmatched = match_products_with_database(extracted_products, all_products)
                
                return render_template('inventory/ocr_review.html',
                                     matched=matched,
                                     unmatched=unmatched,
                                     extracted_text=extracted_text)
                
            except Exception as e:
                flash(f'OCR processing failed: {str(e)}', 'danger')
                if filepath:
                    try:
                        os.remove(filepath)
                    except:
                        pass
                return redirect(url_for('inventory.ocr_upload'))
        else:
            flash('Invalid file type. Only PNG, JPG, JPEG allowed.', 'danger')
            return redirect(url_for('inventory.ocr_upload'))
    
    return render_template('inventory/ocr_upload.html')


@inventory_bp.route('/ocr-confirm', methods=['POST'])
@login_required
@owner_required
def ocr_confirm():
    data = request.get_json()
    items = data.get('items', [])
    
    if not items:
        return jsonify({'success': False, 'message': 'No items to process'}), 400
    
    try:
        for item in items:
            product_id = item['product_id']
            quantity = int(item['quantity'])
            
            product = Product.query.get(product_id)
            if not product:
                continue
            
            inventory = Inventory.query.filter_by(product_id=product_id).first()
            if not inventory:
                inventory = Inventory(product_id=product_id, quantity=0)
                db.session.add(inventory)
            
            old_quantity = inventory.quantity
            inventory.quantity += quantity
            
            # Log adjustment
            adjustment = StockAdjustment(
                product_id=product_id,
                adjusted_by=current_user.id,
                old_quantity=old_quantity,
                new_quantity=inventory.quantity,
                adjustment_type='addition',
                reason='OCR Bill Upload'
            )
            db.session.add(adjustment)
            
            # Log activity
            log = ActivityLog(
                user_id=current_user.id,
                action=f'OCR stock addition: {product.name} +{quantity}',
                entity_type='inventory',
                entity_id=inventory.id,
                ip_address=request.remote_addr
            )
            db.session.add(log)
        
        db.session.commit()
        return jsonify({'success': True, 'message': f'{len(items)} products updated successfully'})
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500


@inventory_bp.route('/approvals')
@login_required
@owner_required
def view_approvals():
    from app.models.stock_approval import StockApproval
    
    pending = StockApproval.query.filter_by(status='pending').order_by(StockApproval.created_at.desc()).all()
    
    return render_template('inventory/approvals.html', pending_approvals=pending)


@inventory_bp.route('/approve/<int:approval_id>', methods=['POST'])
@login_required
@owner_required
def approve_adjustment(approval_id):
    from app.models.stock_approval import StockApproval
    
    approval = StockApproval.query.get_or_404(approval_id)
    action = request.form.get('action')  # 'approve' or 'reject'
    product = Product.query.get(approval.product_id)
    
    if action == 'approve':
        # Apply the adjustment - ONLY ON APPROVAL
        inventory = Inventory.query.filter_by(product_id=approval.product_id).first()
        
        if not inventory:
            flash('Inventory record not found.', 'danger')
            return redirect(url_for('inventory.view_approvals'))
        
        # Record the adjustment
        adjustment = StockAdjustment(
            product_id=approval.product_id,
            adjusted_by=approval.requested_by,
            old_quantity=approval.old_quantity,
            new_quantity=approval.new_quantity,
            adjustment_type='correction',
            reason=f"Approved: {approval.reason}"
        )
        db.session.add(adjustment)
        
        # NOW apply the stock change
        inventory.quantity = approval.new_quantity
        
        # Log activity
        log = ActivityLog(
            user_id=current_user.id,
            action=f'Approved stock adjustment for {product.name}: {approval.old_quantity} → {approval.new_quantity}',
            entity_type='inventory',
            entity_id=inventory.id,
            details=f'Approved request from user ID {approval.requested_by}',
            ip_address=request.remote_addr
        )
        db.session.add(log)
        
        # Update approval status
        approval.status = 'approved'
        approval.approved_by = current_user.id
        approval.reviewed_at = datetime.utcnow()
        
        db.session.commit()
        flash(f'Stock adjustment approved and applied for "{product.name}"!', 'success')
        
    else:
        # REJECT - Do NOT change inventory (it was never changed)
        approval.status = 'rejected'
        approval.approved_by = current_user.id
        approval.reviewed_at = datetime.utcnow()
        
        # Log rejection
        log = ActivityLog(
            user_id=current_user.id,
            action=f'Rejected stock adjustment request for {product.name}',
            entity_type='inventory',
            entity_id=approval.id,
            details=f'Rejected request from user ID {approval.requested_by}. No changes applied.',
            ip_address=request.remote_addr
        )
        db.session.add(log)
        
        db.session.commit()
        flash(f'Stock adjustment request for "{product.name}" rejected. No changes made to inventory.', 'info')
    
    return redirect(url_for('inventory.view_approvals'))
