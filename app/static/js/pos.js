// app/static/js/pos.js
let cart = [];
let inventoryItems = [];
let customersLoaded = false;
let pharmacyAccountsLoaded = false;

document.addEventListener('DOMContentLoaded', async () => {
    await loadInventory();
    setupSearch();
});

async function loadInventory() {
    try {
        const res = await fetch('/inventory/api/products');
        const result = await res.json();
        if (result.success) {
            inventoryItems = result.data; 
        }
    } catch (error) {
        console.error("Failed to fetch inventory:", error);
    }
}

function setupSearch() {
    const searchInput = document.getElementById('productSearch');
    const searchResults = document.getElementById('searchResults');

    searchInput.addEventListener('input', function() {
        const query = this.value.toLowerCase().trim();
        searchResults.innerHTML = ''; 

        if (query === '') return;

        const matches = inventoryItems.filter(item => 
            item.name.toLowerCase().includes(query) || 
            (item.barcode && item.barcode.includes(query))
        );

        if (matches.length === 0) {
            searchResults.innerHTML = '<div style="padding: 10px; color: #666;">No items found.</div>';
            return;
        }

        matches.forEach(item => {
            const validPrice = item.price || item.unit_price || item.selling_price || item.retail_price || 0;
            const isOutOfStock = item.stock_quantity <= 0;

            const resultDiv = document.createElement('div');
            resultDiv.style.padding = '10px';
            resultDiv.style.borderBottom = '1px solid #eee';
            resultDiv.style.display = 'flex';
            resultDiv.style.justifyContent = 'space-between';
            resultDiv.style.background = 'white';

            if (isOutOfStock) {
                resultDiv.style.opacity = '0.5';
                resultDiv.style.cursor = 'not-allowed';
                resultDiv.innerHTML = `
                    <span style="font-weight: bold; text-decoration: line-through;">${item.name}</span>
                    <span style="color: #dc3545; font-weight: bold;">Out of Stock</span>
                `;
            } else {
                resultDiv.style.cursor = 'pointer';
                resultDiv.onmouseover = () => resultDiv.style.background = '#f8f9fa';
                resultDiv.onmouseout = () => resultDiv.style.background = 'white';
                resultDiv.innerHTML = `
                    <span style="font-weight: bold;">${item.name}</span>
                    <span style="color: #28a745; font-weight: bold;">Rs. ${validPrice} <span style="color: #666; font-size: 0.8em; font-weight: normal;">(Stock: ${item.stock_quantity})</span></span>
                `;
            }

            resultDiv.onclick = () => {
                if (isOutOfStock) {
                    alert("This item is completely out of stock!");
                    return;
                }
                addToCart(item.id, item.name, validPrice, item.stock_quantity);
                searchInput.value = '';
                searchResults.innerHTML = '';
                searchInput.focus(); 
            };

            searchResults.appendChild(resultDiv);
        });
    });
}

function addToCart(id, name, price, maxStock) {
    const existingItemIndex = cart.findIndex(item => item.id === id);
    
    if (existingItemIndex > -1) {
        if (cart[existingItemIndex].quantity + 1 > maxStock) {
            alert(`Cannot add more! Only ${maxStock} units of ${name} left in stock.`);
            return;
        }
        cart[existingItemIndex].quantity += 1;
    } else {
        cart.push({ id: id, name: name, price: parseFloat(price), quantity: 1, maxStock: maxStock });
    }
    updateCartUI();
}

function updateCartUI() {
    const tbody = document.getElementById('cartBody');
    tbody.innerHTML = '';
    let total = 0;

    cart.forEach((item, index) => {
        const subtotal = item.price * item.quantity;
        total += subtotal;
        tbody.innerHTML += `
            <tr>
                <td style="font-weight: bold;">${item.name}</td>
                <td>Rs. ${item.price}</td>
                <td>
                    <input type="number" min="1" max="${item.maxStock}" value="${item.quantity}" 
                           onchange="updateQty(${index}, this.value)" style="width: 70px; padding: 5px;" class="form-control">
                </td>
                <td style="font-weight: bold; color: #333;">Rs. ${subtotal.toFixed(2)}</td>
                <td><button onclick="removeItem(${index})" style="background: #dc3545; color: white; border: none; padding: 6px 12px; border-radius: 4px; cursor: pointer;">X</button></td>
            </tr>
        `;
    });

    document.getElementById('cartTotal').innerText = total.toFixed(2);
}

function updateQty(index, newQty) {
    let qty = parseInt(newQty);
    const max = cart[index].maxStock;
    
    if (qty > max) {
        alert(`Stock limit reached! Only ${max} units available.`);
        qty = max;
    }
    
    if (qty > 0) cart[index].quantity = qty;
    updateCartUI();
}

function removeItem(index) {
    cart.splice(index, 1);
    updateCartUI();
}

document.getElementById('paymentType').addEventListener('change', async function() {
    const customerGroup = document.getElementById('khataCustomerGroup');
    const digitalGroup = document.getElementById('digitalPaymentGroup');

    if (this.value === 'Monthly Khata') {
        customerGroup.classList.remove('hidden');
        digitalGroup.classList.add('hidden');
        if (!customersLoaded) await loadCustomers();
        
    } else if (this.value === 'Raast/Digital') {
        digitalGroup.classList.remove('hidden');
        customerGroup.classList.add('hidden');
        if (!pharmacyAccountsLoaded) await loadPharmacyAccounts();
        
    } else {
        customerGroup.classList.add('hidden');
        digitalGroup.classList.add('hidden');
    }
});

async function loadCustomers() {
    try {
        const res = await fetch('/finance/api/customers');
        const result = await res.json();
        if (result.success) {
            const select = document.getElementById('customerId');
            result.data.forEach(cust => {
                select.innerHTML += `<option value="${cust.id}">${cust.full_name} (${cust.phone_number})</option>`;
            });
            customersLoaded = true;
        }
    } catch (error) {
        console.error("Failed to load customers.");
    }
}

async function loadPharmacyAccounts() {
    try {
        const res = await fetch('/pos/api/pharmacy-accounts');
        const result = await res.json();
        
        if (result.success) {
            const select = document.getElementById('digitalAccount');
            result.data.forEach(acc => {
                const accountLabel = `${acc.account_name} (${acc.account_number})`;
                select.innerHTML += `<option value="${acc.id}">${accountLabel}</option>`;
            });
            pharmacyAccountsLoaded = true;
        }
    } catch (error) {
        console.error("Failed to load pharmacy accounts.");
    }
}

document.getElementById('checkoutBtn').addEventListener('click', async function() {
    if (cart.length === 0) return alert("Cart is empty.");

    const paymentType = document.getElementById('paymentType').value;
    const customerId = document.getElementById('customerId').value;
    const totalAmount = parseFloat(document.getElementById('cartTotal').innerText);
    
    const accountIdInput = document.getElementById('digitalAccount') ? document.getElementById('digitalAccount').value : '';
    const transactionRef = document.getElementById('transactionRef') ? document.getElementById('transactionRef').value : '';

    if (paymentType === 'Monthly Khata' && !customerId) {
        return alert("Please select a customer for Khata transactions.");
    }
    
    if (paymentType === 'Raast/Digital' && !accountIdInput) {
        return alert("Please select which bank account received the money.");
    }

    if (isNaN(totalAmount) || totalAmount <= 0) {
        return alert("Error: Order total is invalid. Please check the item prices.");
    }

    this.disabled = true;
    this.innerText = 'Processing...';
    const msgDiv = document.getElementById('checkoutMessage');
    msgDiv.style.color = 'blue';
    msgDiv.innerText = 'Processing transaction...';

    try {
        const response = await fetch('/pos/api/checkout', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                cart: cart,
                payment_type: paymentType,
                total_amount: totalAmount,
                customer_id: customerId ? parseInt(customerId) : null,
                account_id: (paymentType === 'Raast/Digital' && accountIdInput) ? parseInt(accountIdInput) : null,
                transaction_reference: paymentType === 'Raast/Digital' ? transactionRef : null
            })
        });

        const result = await response.json();

        if (response.ok && result.success) {
            msgDiv.style.color = 'green';
            msgDiv.style.fontWeight = 'bold';
            msgDiv.innerText = '✅ Sale Successful! Generating receipt...';
            
            setTimeout(() => {
                window.open('/pos/receipt/' + result.sale_id, 'Receipt', 'width=450,height=700,menubar=no,toolbar=no');
            }, 500);

            setTimeout(() => {
                cart = []; 
                updateCartUI();
                msgDiv.innerText = '';
                document.getElementById('checkoutBtn').disabled = false;
                document.getElementById('checkoutBtn').innerText = 'Complete Sale';
                loadInventory(); 
            }, 2000);
            
        } else {
            msgDiv.style.color = 'red';
            msgDiv.innerText = result.message || 'Error processing sale.';
            this.disabled = false;
            this.innerText = 'Complete Sale';
        }
    } catch (error) {
        console.error("Checkout Error:", error);
        msgDiv.style.color = 'red';
        msgDiv.innerText = 'Network error. Could not reach the server.';
        this.disabled = false;
        this.innerText = 'Complete Sale';
    }
});