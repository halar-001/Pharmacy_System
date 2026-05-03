// app/static/js/ledger.js

let activeCustomerId = null; // Used for tracking who we are updating/viewing

document.addEventListener('DOMContentLoaded', loadLedgers);

async function loadLedgers() {
    const tbody = document.getElementById('customersBody');
    tbody.innerHTML = '<tr><td colspan="5">Loading customers...</td></tr>';
    
    try {
        const res = await fetch('/finance/api/customers');
        const result = await res.json();
        
        if (result.success) {
            tbody.innerHTML = '';
            for (let cust of result.data) {
                // Fetch live balance for each customer
                const balRes = await fetch(`/finance/api/customers/${cust.id}/balance`);
                const balData = await balRes.json();
                const balance = balData.success ? balData.balance : 0;
                
                let balanceDisplay = balance > 0 
                    ? `<span style="color: red; font-weight: bold;">Rs. ${balance.toFixed(2)}</span>` 
                    : `<span style="color: green;">Settled</span>`;

                tbody.innerHTML += `
                    <tr>
                        <td>${cust.full_name}</td>
                        <td>${cust.phone_number || '-'}</td>
                        <td>${cust.address || '-'}</td>
                        <td>${balanceDisplay}</td>
                        <td>
                            <div style="display: flex; gap: 8px; flex-wrap: wrap;">
                                <button onclick="openDetailsModal(${cust.id}, \`${cust.full_name}\`, \`${cust.phone_number || ''}\`, \`${cust.address || ''}\`)" style="padding: 5px 10px; background: #007bff; color: white; border: none; border-radius: 3px; cursor: pointer;">Details</button>
                                
                                ${balance > 0 ? `<button onclick="openPaymentModal(${cust.id}, '${cust.full_name}')" style="padding: 5px 10px; background: #27ae60; color: white; border: none; border-radius: 3px; cursor: pointer;">Collect</button>` : ''}
                            </div>
                        </td>
                    </tr>
                `;
            }
        }
    } catch (error) {
        tbody.innerHTML = '<tr><td colspan="5" style="color:red;">Failed to load data.</td></tr>';
    }
}

// Add New Customer
document.getElementById('addCustomerForm')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const payload = {
        full_name: document.getElementById('custName').value,
        phone_number: document.getElementById('custPhone').value,
        address: document.getElementById('custAddress').value
    };

    const res = await fetch('/finance/api/customers', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
    });
    
    if (res.ok) {
        document.getElementById('addCustomerForm').reset();
        document.getElementById('addCustomerModal').style.display = 'none';
        loadLedgers(); // Refresh table
    }
});

// Payment Collection
function openPaymentModal(id, name) {
    document.getElementById('paymentModal').style.display = 'block';
    document.getElementById('detailsModal').style.display = 'none'; // Hide details if open
    document.getElementById('payCustomerId').value = id;
    document.getElementById('payCustomerName').innerText = name;
}

document.getElementById('paymentForm')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const payload = {
        customer_id: document.getElementById('payCustomerId').value,
        amount: parseFloat(document.getElementById('payAmount').value)
    };

    const res = await fetch('/finance/api/ledgers/pay', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
    });

    if (res.ok) {
        document.getElementById('paymentForm').reset();
        document.getElementById('paymentModal').style.display = 'none';
        loadLedgers(); 
    }
});

// ==========================================
// NEW: DETAILS, UPDATE, DELETE & HISTORY LOGIC
// ==========================================

function openDetailsModal(id, name, phone, address) {
    activeCustomerId = id;
    document.getElementById('detailsModal').style.display = 'block';
    document.getElementById('paymentModal').style.display = 'none'; // Hide payment if open
    
    // Fill Headers
    document.getElementById('detCustomerName').innerText = name;
    document.getElementById('detCustomerInfo').innerText = `${phone || 'No Phone'} | ${address || 'No Address'}`;
    
    // Fill Update Form Inputs
    document.getElementById('updCustName').value = name;
    document.getElementById('updCustPhone').value = phone;
    document.getElementById('updCustAddress').value = address;

    // Set Default dates to last 30 days
    const d = new Date();
    document.getElementById('histEndDate').valueAsDate = d;
    d.setDate(d.getDate() - 30);
    document.getElementById('histStartDate').valueAsDate = d;

    loadCustomerHistory();
}

async function loadCustomerHistory() {
    if (!activeCustomerId) return;
    const start = document.getElementById('histStartDate').value;
    const end = document.getElementById('histEndDate').value;
    
    const tbody = document.getElementById('historyBody');
    tbody.innerHTML = '<tr><td colspan="4">Loading history...</td></tr>';

    const res = await fetch(`/finance/api/history/${activeCustomerId}?start_date=${start}&end_date=${end}`);
    const result = await res.json();
    
    tbody.innerHTML = '';
    if (result.success && result.data.length > 0) {
        result.data.forEach(row => {
            tbody.innerHTML += `
                <tr>
                    <td style="white-space: nowrap;">${row.sale_date}</td>
                    <td>#${row.sale_id}</td>
                    <td style="line-height: 1.4;">${row.items_bought}</td>
                    <td style="font-weight:bold; color: #dc3545;">Rs. ${row.total_amount}</td>
                </tr>
            `;
        });
    } else {
        tbody.innerHTML = '<tr><td colspan="4" style="text-align:center;">No purchases found in this timeframe.</td></tr>';
    }
}

document.getElementById('updateCustomerForm')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    if (!activeCustomerId) return;

    const payload = {
        full_name: document.getElementById('updCustName').value,
        phone_number: document.getElementById('updCustPhone').value,
        address: document.getElementById('updCustAddress').value
    };

    const res = await fetch(`/finance/api/customers/${activeCustomerId}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
    });
    
    if (res.ok) {
        alert("Customer updated successfully.");
        document.getElementById('detailsModal').style.display = 'none';
        loadLedgers();
    }
});

async function deleteCustomer() {
    if (!activeCustomerId) return;
    if (!confirm("Are you sure? This will remove the customer from the list but keep their past financial records safe.")) return;
    
    const res = await fetch(`/finance/api/customers/${activeCustomerId}`, { method: 'DELETE' });
    if (res.ok) {
        document.getElementById('detailsModal').style.display = 'none';
        loadLedgers();
    }
}