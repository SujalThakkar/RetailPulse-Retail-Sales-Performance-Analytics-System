// Billing Page JavaScript

let billItems = [];
let searchTimeout;

// Product search functionality
const productSearch = document.getElementById('productSearch');
const searchResults = document.getElementById('searchResults');

if (productSearch) {
    productSearch.addEventListener('input', function() {
        const query = this.value.trim();
        
        clearTimeout(searchTimeout);
        
        if (query.length < 1) {
            searchResults.innerHTML = '';
            return;
        }
        
        searchTimeout = setTimeout(() => {
            fetch(`/products/api/search?q=${encodeURIComponent(query)}`)
                .then(response => {
                    if (!response.ok) {
                        throw new Error('Network response was not ok');
                    }
                    return response.json();
                })
                .then(data => {
                    console.log('Search results:', data); // Debug line
                    displaySearchResults(data);
                })
                .catch(error => {
                    console.error('Search error:', error);
                    searchResults.innerHTML = '<div class="list-group-item text-danger">Search failed. Check console for errors.</div>';
                });
        }, 300);
    });
}

function displaySearchResults(products) {
    if (!products || products.length === 0) {
        searchResults.innerHTML = '<div class="list-group-item text-muted">No products found</div>';
        return;
    }
    
    let html = '<div class="list-group">';
    products.forEach(product => {
        const escapedName = String(product.name).replace(/'/g, "\\'");
        html += `
            <a href="#" class="list-group-item list-group-item-action product-result-item" 
               onclick="addProductToBill(${product.id}, '${escapedName}', ${product.price}, ${product.cost}, ${product.stock}); return false;">
                <div>
                    <div class="product-name">${product.name}</div>
                    <small class="product-stock">Stock: ${product.stock} | ${product.category}</small>
                </div>
                <div class="product-price">₹${product.price.toFixed(2)}</div>
            </a>
        `;
    });
    html += '</div>';
    searchResults.innerHTML = html;
}

function addProductToBill(productId, productName, price, cost, stock) {
    console.log('Adding product:', productId, productName); // Debug line
    
    // Check if product already in bill
    const existingItem = billItems.find(item => item.product_id === productId);
    
    if (existingItem) {
        if (existingItem.quantity >= stock) {
            alert('Cannot add more. Insufficient stock!');
            return;
        }
        existingItem.quantity++;
    } else {
        if (stock === 0) {
            alert('Product out of stock!');
            return;
        }
        billItems.push({
            product_id: productId,
            name: productName,
            price: price,
            cost: cost,
            quantity: 1,
            stock: stock
        });
    }
    
    // Clear search
    productSearch.value = '';
    searchResults.innerHTML = '';
    
    updateBillTable();
}

function updateBillTable() {
    const tbody = document.getElementById('billItemsBody');
    const emptyRow = document.getElementById('emptyRow');
    
    if (billItems.length === 0) {
        if (emptyRow) emptyRow.style.display = 'table-row';
        updateBillSummary();
        return;
    }
    
    if (emptyRow) emptyRow.style.display = 'none';
    
    let html = '';
    billItems.forEach((item, index) => {
        const subtotal = item.price * item.quantity;
        html += `
            <tr>
                <td>${item.name}</td>
                <td>₹${item.price.toFixed(2)}</td>
                <td>
                    <div class="input-group input-group-sm" style="width: 150px;">
                        <button class="btn btn-outline-secondary" type="button" onclick="decreaseQuantity(${index})">-</button>
                        <input type="number" class="form-control quantity-input text-center" value="${item.quantity}" 
                               onchange="updateQuantity(${index}, this.value)" min="1" max="${item.stock}">
                        <button class="btn btn-outline-secondary" type="button" onclick="increaseQuantity(${index})">+</button>
                    </div>
                    <small class="text-muted">Max: ${item.stock}</small>
                </td>
                <td><strong>₹${subtotal.toFixed(2)}</strong></td>
                <td>
                    <button class="btn btn-sm btn-danger btn-remove-item" onclick="removeItem(${index})">
                        <i class="fas fa-trash"></i>
                    </button>
                </td>
            </tr>
        `;
    });
    
    tbody.innerHTML = html;
    updateBillSummary();
}

function increaseQuantity(index) {
    const item = billItems[index];
    if (item.quantity >= item.stock) {
        alert('Maximum stock reached!');
        return;
    }
    item.quantity++;
    updateBillTable();
}

function decreaseQuantity(index) {
    const item = billItems[index];
    if (item.quantity > 1) {
        item.quantity--;
        updateBillTable();
    }
}

function updateQuantity(index, newQuantity) {
    const quantity = parseInt(newQuantity);
    const item = billItems[index];
    
    if (quantity < 1 || quantity > item.stock) {
        alert('Invalid quantity!');
        updateBillTable();
        return;
    }
    
    item.quantity = quantity;
    updateBillTable();
}

function removeItem(index) {
    billItems.splice(index, 1);
    updateBillTable();
}

function updateBillSummary() {
    const totalItems = billItems.length;
    const totalAmount = billItems.reduce((sum, item) => sum + (item.price * item.quantity), 0);
    
    document.getElementById('totalItems').textContent = totalItems;
    document.getElementById('totalAmount').textContent = totalAmount.toFixed(2);
    
    const completeBillBtn = document.getElementById('completeBillBtn');
    if (completeBillBtn) {
        completeBillBtn.disabled = totalItems === 0;
    }
}

// Complete bill
const completeBillBtn = document.getElementById('completeBillBtn');
if (completeBillBtn) {
    completeBillBtn.addEventListener('click', function() {
        if (billItems.length === 0) {
            alert('Add items to bill first!');
            return;
        }
        
        const paymentMethod = document.getElementById('paymentMethod').value;
        
        const billData = {
            items: billItems.map(item => ({
                product_id: item.product_id,
                quantity: item.quantity
            })),
            payment_method: paymentMethod
        };
        
        // Show loading
        const loadingHtml = '<div class="spinner-border spinner-border-sm me-2"></div>Processing...';
        const originalHtml = completeBillBtn.innerHTML;
        completeBillBtn.innerHTML = loadingHtml;
        completeBillBtn.disabled = true;
        
        fetch('/billing/create', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(billData)
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                alert('Bill created successfully!');
                billItems = [];
                updateBillTable();
                
                // Redirect to bill view
                setTimeout(() => {
                    window.location.href = `/billing/view/${data.bill_id}`;
                }, 1000);
            } else {
                alert('Error: ' + data.message);
                completeBillBtn.innerHTML = originalHtml;
                completeBillBtn.disabled = false;
            }
        })
        .catch(error => {
            console.error('Bill creation error:', error);
            alert('Failed to create bill. Check console for details.');
            completeBillBtn.innerHTML = originalHtml;
            completeBillBtn.disabled = false;
        });
    });
}

// Clear bill
const clearBillBtn = document.getElementById('clearBillBtn');
if (clearBillBtn) {
    clearBillBtn.addEventListener('click', function() {
        if (billItems.length === 0) return;
        
        if (confirm('Are you sure you want to clear all items?')) {
            billItems = [];
            updateBillTable();
        }
    });
}
