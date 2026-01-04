def validate_product_data(data):
    errors = []
    
    if not data.get('name') or len(data['name'].strip()) == 0:
        errors.append('Product name is required')
    
    if not data.get('category') or len(data['category'].strip()) == 0:
        errors.append('Category is required')
    
    try:
        cost_price = float(data.get('cost_price', 0))
        if cost_price <= 0:
            errors.append('Cost price must be greater than 0')
    except (ValueError, TypeError):
        errors.append('Invalid cost price')
    
    try:
        selling_price = float(data.get('selling_price', 0))
        if selling_price <= 0:
            errors.append('Selling price must be greater than 0')
    except (ValueError, TypeError):
        errors.append('Invalid selling price')
    
    try:
        cost_price = float(data.get('cost_price', 0))
        selling_price = float(data.get('selling_price', 0))
        if selling_price < cost_price:
            errors.append('Selling price cannot be less than cost price')
    except:
        pass
    
    try:
        reorder_level = int(data.get('reorder_level', 0))
        if reorder_level < 0:
            errors.append('Reorder level cannot be negative')
    except (ValueError, TypeError):
        errors.append('Invalid reorder level')
    
    return errors

def validate_stock_adjustment(product_id, new_quantity, reason):
    errors = []
    
    if not product_id:
        errors.append('Product ID is required')
    
    try:
        qty = int(new_quantity)
        if qty < 0:
            errors.append('Quantity cannot be negative')
    except (ValueError, TypeError):
        errors.append('Invalid quantity')
    
    if not reason or len(reason.strip()) == 0:
        errors.append('Reason for adjustment is required')
    
    return errors
