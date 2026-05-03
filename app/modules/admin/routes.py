# app/modules/admin/routes.py
from flask import Blueprint, request, jsonify, render_template, session, Response
from app.core.decorators import login_required, requires_roles
from app.core.database import get_db_connection
import csv
from io import StringIO
from datetime import datetime

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

@admin_bp.route('/', methods=['GET'])
@login_required
@requires_roles('Super Admin', 'Manager')
def view_admin_panel():
    """Renders the main Admin Dashboard."""
    return render_template('admin/index.html')

# --- PROFILE MANAGEMENT ---
@admin_bp.route('/api/profile', methods=['POST'])
@login_required
def update_profile():
    data = request.get_json()
    full_name = data.get('full_name')
    # Add password update logic here if needed!
    
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("UPDATE users SET full_name = %s WHERE id = %s", (full_name, session['user_id']))
        connection.commit()
        return jsonify({'success': True, 'message': 'Profile updated successfully.'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500
    finally:
        connection.close()

# --- PHARMACY ACCOUNTS MANAGEMENT ---
@admin_bp.route('/api/accounts', methods=['POST'])
@login_required
@requires_roles('Super Admin', 'Manager')
def add_account():
    data = request.get_json()
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                INSERT INTO pharmacy_accounts (account_name, account_number, account_type) 
                VALUES (%s, %s, %s)
            """, (data['account_name'], data['account_number'], data['account_type']))
        connection.commit()
        return jsonify({'success': True, 'message': 'Account added successfully.'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500
    finally:
        connection.close()

@admin_bp.route('/api/accounts/<int:account_id>', methods=['DELETE'])
@login_required
@requires_roles('Super Admin', 'Manager')
def remove_account(account_id):
    """SOFT DELETE: Hides the account from POS but keeps it for past receipts."""
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("UPDATE pharmacy_accounts SET is_active = FALSE WHERE id = %s", (account_id,))
        connection.commit()
        return jsonify({'success': True, 'message': 'Account removed from active list.'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500
    finally:
        connection.close()

# --- LEDGER & REPORTING ---
@admin_bp.route('/api/ledger', methods=['GET'])
@login_required
@requires_roles('Super Admin', 'Manager')
def get_ledger():
    start_date = request.args.get('start_date') + " 00:00:00"
    end_date = request.args.get('end_date') + " 23:59:59"
    
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT s.id as sale_id, s.sale_date, s.total_amount, s.payment_type, 
                       pa.account_name, s.transaction_reference, u.full_name as cashier
                FROM sales s
                LEFT JOIN pharmacy_accounts pa ON s.account_id = pa.id
                LEFT JOIN users u ON s.user_id = u.id
                WHERE s.sale_date BETWEEN %s AND %s
                ORDER BY s.sale_date DESC
            """, (start_date, end_date))
            ledger = cursor.fetchall()
            
            # Format dates for JSON
            for row in ledger:
                row['sale_date'] = row['sale_date'].strftime('%Y-%m-%d %H:%M')
                
            return jsonify({'success': True, 'data': ledger})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500
    finally:
        connection.close()

@admin_bp.route('/api/ledger/download', methods=['GET'])
@login_required
@requires_roles('Super Admin', 'Manager')
def download_ledger():
    """Generates a CSV file of the ledger to download."""
    start_date = request.args.get('start_date') + " 00:00:00"
    end_date = request.args.get('end_date') + " 23:59:59"
    
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT s.id, s.sale_date, s.total_amount, s.payment_type, 
                       COALESCE(pa.account_name, 'N/A') as account_name, 
                       COALESCE(s.transaction_reference, 'N/A') as ref, 
                       u.full_name as cashier
                FROM sales s
                LEFT JOIN pharmacy_accounts pa ON s.account_id = pa.id
                LEFT JOIN users u ON s.user_id = u.id
                WHERE s.sale_date BETWEEN %s AND %s
                ORDER BY s.sale_date DESC
            """, (start_date, end_date))
            ledger = cursor.fetchall()

        # Build CSV Memory File
        si = StringIO()
        cw = csv.writer(si)
        # Headers
        cw.writerow(['Receipt ID', 'Date/Time', 'Total Amount (Rs)', 'Payment Type', 'Receiving Account', 'Tx Reference', 'Cashier'])
        # Rows
        for row in ledger:
            cw.writerow([row['id'], row['sale_date'].strftime('%Y-%m-%d %H:%M'), row['total_amount'], row['payment_type'], row['account_name'], row['ref'], row['cashier']])
        
        output = Response(si.getvalue(), mimetype='text/csv')
        output.headers["Content-Disposition"] = f"attachment; filename=Pharmacy_Ledger_{datetime.now().strftime('%Y%m%d')}.csv"
        return output
        
    except Exception as e:
        return f"Error generating CSV: {str(e)}", 500
    finally:
        connection.close()
        

@admin_bp.route('/api/ledger/receipt/<int:sale_id>', methods=['GET'])
@login_required
@requires_roles('Super Admin', 'Manager')
def get_receipt_details(sale_id):
    """Fetches full receipt details including all items purchased."""
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            # 1. Get main sale info
            # 1. Get main sale info
            cursor.execute("""
                SELECT s.id, s.sale_date, s.total_amount, s.payment_type,
                       u.full_name as cashier, c.full_name as customer,
                       pa.account_name, pa.account_number
                FROM sales s
                LEFT JOIN users u ON s.user_id = u.id
                LEFT JOIN customers c ON s.customer_id = c.id
                LEFT JOIN pharmacy_accounts pa ON s.account_id = pa.id
                WHERE s.id = %s
            """, (sale_id,))
            sale = cursor.fetchone()

            if not sale:
                return jsonify({'success': False, 'message': 'Sale not found'})

            sale['sale_date'] = sale['sale_date'].strftime('%Y-%m-%d %I:%M %p')

            # 2. Get itemized products for this sale
            cursor.execute("""
                SELECT p.name, si.quantity, si.price_at_sale, (si.quantity * si.price_at_sale) as subtotal
                FROM sale_items si
                JOIN products p ON si.product_id = p.id
                WHERE si.sale_id = %s
            """, (sale_id,))
            items = cursor.fetchall()

            return jsonify({'success': True, 'sale': sale, 'items': items})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500
    finally:
        connection.close()