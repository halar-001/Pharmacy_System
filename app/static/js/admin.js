// app/static/js/admin.js

// --- UI Tab Switching ---
function switchTab(tabId) {
    document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
    document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
    
    event.currentTarget.classList.add('active');
    document.getElementById(tabId).classList.add('active');

    if(tabId === 'accounts') loadAccounts();
}

// --- PROFILE ---
async function updateProfile() {
    const name = document.getElementById('profileName').value;
    const msg = document.getElementById('profileMsg');
    
    const res = await fetch('/admin/api/profile', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ full_name: name })
    });
    
    const data = await res.json();
    msg.innerText = data.message;
    msg.style.color = data.success ? 'green' : 'red';
}

// --- ACCOUNTS ---
async function loadAccounts() {
    const res = await fetch('/pos/api/pharmacy-accounts'); // Reusing our POS route!
    const result = await res.json();
    const tbody = document.getElementById('accountsBody');
    tbody.innerHTML = '';

    if (result.success) {
        result.data.forEach(acc => {
            tbody.innerHTML += `
                <tr>
                    <td>${acc.account_name}</td>
                    <td>${acc.account_number}</td>
                    <td>${acc.account_type}</td>
                    <td><button class="btn btn-danger" onclick="removeAccount(${acc.id})">Remove</button></td>
                </tr>
            `;
        });
    }
}

async function addAccount() {
    const name = document.getElementById('newAccName').value;
    const num = document.getElementById('newAccNum').value;
    const type = document.getElementById('newAccType').value;

    if(!name || !num) return alert("Please fill all fields.");

    await fetch('/admin/api/accounts', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ account_name: name, account_number: num, account_type: type })
    });

    document.getElementById('newAccName').value = '';
    document.getElementById('newAccNum').value = '';
    loadAccounts(); // Refresh table
}

async function removeAccount(id) {
    if(!confirm("Are you sure? This will hide it from the POS.")) return;
    
    await fetch(`/admin/api/accounts/${id}`, { method: 'DELETE' });
    loadAccounts(); // Refresh table
}

// --- LEDGER ---
// Sets default dates to "Today"
document.getElementById('startDate').valueAsDate = new Date();
document.getElementById('endDate').valueAsDate = new Date();

// --- LEDGER ---
async function fetchLedger() {
    const start = document.getElementById('startDate').value;
    const end = document.getElementById('endDate').value;
    if(!start || !end) return alert("Select both dates.");

    const res = await fetch(`/admin/api/ledger?start_date=${start}&end_date=${end}`);
    const result = await res.json();
    const tbody = document.getElementById('ledgerBody');
    tbody.innerHTML = '';

    if (result.success && result.data.length > 0) {
        result.data.forEach(row => {
            const accInfo = row.account_name ? `${row.account_name} (Ref: ${row.transaction_reference || 'N/A'})` : '-';
            tbody.innerHTML += `
                <tr>
                    <td>#${row.sale_id}</td>
                    <td>${row.sale_date}</td>
                    <td>${row.cashier}</td>
                    <td>${row.payment_type}</td>
                    <td style="font-size: 0.9em; color:#555;">${accInfo}</td>
                    <td style="font-weight:bold;">Rs. ${row.total_amount}</td>
                    <td>
                        <button class="btn btn-primary" style="padding: 5px 10px; font-size: 0.85em;" onclick="viewReceipt(${row.sale_id})">View Receipt</button>
                    </td>
                </tr>
            `;
        });
    } else {
        tbody.innerHTML = '<tr><td colspan="7" style="text-align:center;">No records found.</td></tr>';
    }
}

// --- NEW: FETCH & SHOW RECEIPT ---
async function viewReceipt(saleId) {
    const res = await fetch(`/admin/api/ledger/receipt/${saleId}`);
    const result = await res.json();
    
    if (result.success) {
        const sale = result.sale;
        document.getElementById('recId').innerText = sale.id;
        document.getElementById('recDate').innerText = sale.sale_date;
        document.getElementById('recCashier').innerText = sale.cashier || 'System';
        document.getElementById('recCustomer').innerText = sale.customer || 'Walk-in Customer';
        document.getElementById('recPayment').innerText = sale.payment_type;
        document.getElementById('recAccName').innerText = sale.account_name || '-';
        document.getElementById('recAccNum').innerText = sale.account_number || '-';
        document.getElementById('recTotal').innerText = sale.total_amount;
        

        const tbody = document.getElementById('recItems');
        tbody.innerHTML = '';
        
        result.items.forEach(item => {
            tbody.innerHTML += `
                <tr>
                    <td style="padding: 8px 0; border-bottom: 1px solid #f9f9f9;">${item.name}</td>
                    <td style="padding: 8px 0; text-align: center; border-bottom: 1px solid #f9f9f9;">${item.quantity}</td>
                    <td style="padding: 8px 0; text-align: right; border-bottom: 1px solid #f9f9f9;">${item.price_at_sale}</td>
                    <td style="padding: 8px 0; text-align: right; border-bottom: 1px solid #f9f9f9;">${item.subtotal}</td>
                </tr>
            `;
        });

        // Show the modal using flex so it centers perfectly
        document.getElementById('receiptModal').style.display = 'flex';
    } else {
        alert("Error loading receipt: " + result.message);
    }
}

function downloadCSV() {
    const start = document.getElementById('startDate').value;
    const end = document.getElementById('endDate').value;
    if(!start || !end) return alert("Select both dates first.");
    
    // Redirecting directly triggers the browser file download
    window.location.href = `/admin/api/ledger/download?start_date=${start}&end_date=${end}`;
}