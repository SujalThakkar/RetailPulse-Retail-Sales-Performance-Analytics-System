import easyocr
import re
import os
import warnings
warnings.filterwarnings('ignore')

# Initialize EasyOCR in CPU mode (no GPU/PyTorch needed)
reader = None

def get_reader():
    """Lazy load reader to save memory"""
    global reader
    if reader is None:
        reader = easyocr.Reader(['en'], gpu=False, verbose=False)
    return reader

def extract_text_from_image(image_path):
    """Extract text from image using EasyOCR"""
    try:
        ocr_reader = get_reader()
        result = ocr_reader.readtext(image_path)
        
        # Combine all detected text with newlines
        text = '\n'.join([detection[1] for detection in result])
        return text
    except Exception as e:
        raise Exception(f"OCR extraction failed: {str(e)}")

def parse_bill_text(text):
    """Parse extracted text to identify products and quantities"""
    lines = text.split('\n')
    products = []
    
    # Clean and combine lines
    cleaned_lines = []
    for line in lines:
        line = line.strip()
        if line and len(line) > 1:
            cleaned_lines.append(line)
    
    # Try to combine multi-line entries
    i = 0
    while i < len(cleaned_lines):
        line = cleaned_lines[i]
        
        # Skip header/invoice info
        if any(word in line.lower() for word in ['gst', 'invoice', 'bill', 'total', 'date', 'gstin']):
            i += 1
            continue
        
        # Pattern 1: Product Name - Qty: 10 - Rs 450 (single line)
        pattern1 = r'(.+?)\s*-?\s*(?:qty|quantity|Qty|Quantity|QTY)[\s:]*(\d+)\s*-?\s*(?:price|Price|PRICE|rs|Rs|₹)?[\s:]*(\d+(?:\.\d+)?)'
        match1 = re.search(pattern1, line, re.IGNORECASE)
        
        if match1:
            product_name = match1.group(1).strip()
            quantity = int(match1.group(2))
            price = float(match1.group(3))
            
            if len(product_name) > 2 and quantity > 0:
                products.append({
                    'name': product_name,
                    'quantity': quantity,
                    'price': price
                })
            i += 1
            continue
        
        # Pattern 2: Multi-line format
        # Line 1: Product Name
        # Line 2: Qty: 10 or just 10
        # Line 3: Rs 450 or just 450
        
        # Check if this looks like a product name
        if not any(char.isdigit() for char in line) or 'kg' in line.lower() or 'ltr' in line.lower():
            product_name = line
            quantity = None
            price = None
            
            # Look ahead for quantity
            if i + 1 < len(cleaned_lines):
                next_line = cleaned_lines[i + 1]
                
                # Try to extract quantity
                qty_match = re.search(r'(?:qty|quantity)?[\s:]*(\d+)', next_line, re.IGNORECASE)
                if qty_match:
                    quantity = int(qty_match.group(1))
                    
                    # Look ahead for price
                    if i + 2 < len(cleaned_lines):
                        price_line = cleaned_lines[i + 2]
                        price_match = re.search(r'(?:rs|Rs|₹)?[\s:]*(\d+(?:\.\d+)?)', price_line, re.IGNORECASE)
                        if price_match:
                            price = float(price_match.group(1))
                            
                            if quantity and price and len(product_name) > 2:
                                products.append({
                                    'name': product_name,
                                    'quantity': quantity,
                                    'price': price
                                })
                                i += 3  # Skip next 2 lines
                                continue
        
        # Pattern 3: Product Name  Number  Number (space separated on one line)
        parts = line.split()
        if len(parts) >= 3:
            # Last two parts might be quantity and price
            try:
                maybe_price = float(parts[-1])
                maybe_qty = int(parts[-2])
                maybe_name = ' '.join(parts[:-2])
                
                if len(maybe_name) > 2 and maybe_qty > 0 and maybe_qty < 1000:
                    products.append({
                        'name': maybe_name,
                        'quantity': maybe_qty,
                        'price': maybe_price
                    })
                    i += 1
                    continue
            except:
                pass
        
        i += 1
    
    return products

def match_products_with_database(extracted_products, db_products):
    """Match OCR extracted products with database products"""
    matched = []
    unmatched = []
    
    for extracted in extracted_products:
        best_match = None
        best_score = 0
        
        extracted_name = extracted['name'].lower()
        
        # Try exact match first
        for db_product in db_products:
            db_name = db_product.name.lower()
            
            # Exact match
            if extracted_name == db_name:
                best_match = db_product
                best_score = 100
                break
            
            # Partial match (contains)
            if extracted_name in db_name or db_name in extracted_name:
                score = 80
                if score > best_score:
                    best_match = db_product
                    best_score = score
            
            # Word match
            extracted_words = set(extracted_name.split())
            db_words = set(db_name.split())
            common_words = extracted_words & db_words
            if common_words:
                score = len(common_words) / max(len(extracted_words), len(db_words)) * 100
                if score > best_score:
                    best_match = db_product
                    best_score = score
        
        if best_match and best_score >= 60:
            matched.append({
                'product_id': best_match.id,
                'product_name': best_match.name,
                'extracted_name': extracted['name'],
                'quantity': extracted['quantity'],
                'price': extracted['price'],
                'match_score': best_score
            })
        else:
            unmatched.append({
                'extracted_name': extracted['name'],
                'quantity': extracted['quantity'],
                'price': extracted['price']
            })
    
    return matched, unmatched
