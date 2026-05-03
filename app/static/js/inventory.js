// app/static/js/inventory.js
// --- INVENTORY LIST RENDERING ---
const inventoryBody = document.getElementById('inventoryBody');

if (inventoryBody) {
    document.addEventListener('DOMContentLoaded', loadInventory);
}

async function loadInventory() {
    const inventoryBody = document.getElementById('inventoryBody');
    if (!inventoryBody) return; // Exit if not on the list page

    inventoryBody.innerHTML = '<tr><td colspan="5">Loading inventory...</td></tr>';
    
    try {
        const response = await fetch('/inventory/api/products');
        const result = await response.json();

        if (result.success && result.data.length > 0) {
            inventoryBody.innerHTML = '';
            
            // Get today's date at midnight for accurate comparison
            const today = new Date();
            today.setHours(0, 0, 0, 0);
            
            result.data.forEach(product => {
                // 1. Stock Status Logic (Checking for 0 first)
                let stockStatusHtml = '';
                if (product.stock_quantity === 0) {
                    // Critical Alert: Out of Stock
                    stockStatusHtml = '<span class="badge danger" style="background: #dc3545; color: white;">Out of Stock</span>';
                } else if (product.stock_quantity <= product.min_stock_level) {
                    // Warning: Low Stock
                    stockStatusHtml = '<span class="badge warning">Low Stock</span>';
                } else {
                    // Good: Healthy
                    stockStatusHtml = '<span class="badge success">Healthy</span>';
                }

                // 2. Expiry Status Logic
                const expDate = new Date(product.expiry_date);
                let expiryHtml = `<small style="color: #666;">Expires: ${product.expiry_date}</small>`;
                
                if (expDate < today) {
                    // Critical Alert: Expired
                    expiryHtml = `<small style="color: #dc3545; font-weight: bold;">EXPIRED: ${product.expiry_date}</small>`;
                }

                // Inject the row into the HTML table
                inventoryBody.innerHTML += `
                    <tr>
                        <td>
                            <strong>${product.name}</strong><br>
                            ${expiryHtml}
                        </td>
                        <td>${product.formula || '-'}</td>
                        <td>
                            ${product.stock_quantity}
                            <br>${stockStatusHtml}
                        </td>
                        <td>Rs. ${product.selling_price}</td>
                        <td>${product.supplier_name || '-'}</td>
                    </tr>
                `;
            });
        } else {
            inventoryBody.innerHTML = '<tr><td colspan="5">No medicines found. Click "+ Add Medicine" to start.</td></tr>';
        }
    } catch (error) {
        inventoryBody.innerHTML = '<tr><td colspan="5" style="color: red;">Failed to load inventory data.</td></tr>';
    }
}

// --- POPULATE SUPPLIER DROPDOWN ON ADD FORM ---
const supplierSelect = document.getElementById('supplierId');

if (supplierSelect) {
    document.addEventListener('DOMContentLoaded', async () => {
        try {
            const res = await fetch('/inventory/api/suppliers');
            const result = await res.json();
            
            if (result.success) {
                result.data.forEach(supplier => {
                    supplierSelect.innerHTML += `<option value="${supplier.id}">${supplier.company_name}</option>`;
                });
            }
        } catch (error) {
            console.error("Failed to fetch suppliers for the form.");
        }
    });
}

document.getElementById('addMedicineForm')?.addEventListener('submit', async function(e) {
    e.preventDefault();
    const msgDiv = document.getElementById('formMessage');
    const btn = document.getElementById('saveBtn');
    
    btn.disabled = true;
    btn.innerText = 'Saving...';

    const selectedSupplier = document.getElementById('supplierId').value;

    const payload = {
        name: document.getElementById('medName').value,
        formula: document.getElementById('medFormula').value,
        purchase_price: parseFloat(document.getElementById('purchasePrice').value),
        selling_price: parseFloat(document.getElementById('sellingPrice').value),
        stock_quantity: parseInt(document.getElementById('stockQty').value),
        expiry_date: document.getElementById('expiryDate').value,
        supplier_id: selectedSupplier ? parseInt(selectedSupplier) : null // NEW LINE
    };

    try {
        const res = await fetch('/inventory/api/products', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const data = await res.json();

        if (res.ok && data.success) {
            msgDiv.style.color = 'green';
            msgDiv.innerText = 'Product added successfully! Returning to list...';
            setTimeout(() => window.location.href = '/inventory', 1500);
        } else {
            msgDiv.style.color = 'red';
            msgDiv.innerText = data.message || 'Failed to add product.';
            btn.disabled = false;
            btn.innerText = 'Save Medicine';
        }
    } catch (err) {
        msgDiv.style.color = 'red';
        msgDiv.innerText = 'Network error.';
        btn.disabled = false;
        btn.innerText = 'Save Medicine';
    }
});