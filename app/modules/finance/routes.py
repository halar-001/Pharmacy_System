# app/modules/finance/routes.py
from flask import Blueprint, request, jsonify, render_template, session
from app.core.decorators import login_required, requires_roles
from app.modules.finance import services
from app.modules.audit.services import log_audit
from app.core.database import get_db_connection # Added this for new routes

finance_bp = Blueprint('finance', __name__, url_prefix='/finance')

# --- HTML Render Routes ---

@finance_bp.route('/ledgers', methods=['GET'])
@requires_roles('Super Admin', 'Manager')
def view_ledgers():
    """Renders the main Khata management screen."""
    return render_template('finance/ledgers.html')

@finance_bp.route('/reports', methods=['GET'])
@requires_roles('Super Admin')
def view_financial_reports():
    """Renders the top-level profit/loss and audit screens."""
    return render_template('finance/reports.html')

# --- API Endpoints ---

@finance_bp.route('/api/customers', methods=['GET'])
@login_required
def api_get_customers():
    """Returns a list of all Khata customers (needed for the POS dropdown)."""
    customers = services.get_all_customers()
    return jsonify({'success': True, 'data': customers}), 200

@finance_bp.route('/api/customers', methods=['POST'])
@requires_roles('Super Admin', 'Manager')
def api_add_customer():
    """Creates a new customer profile."""
    data = request.get_json()
    if 'full_name' not in data:
        return jsonify({'success': False, 'message': 'Customer name is required.'}), 400

    try:
        services.add_customer(data)
        log_audit(session['user_id'], 'ADD_CUSTOMER', f"Created Khata account for {data['full_name']}")
        return jsonify({'success': True, 'message': 'Customer registered successfully.'}), 201
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@finance_bp.route('/api/customers/<int:customer_id>/balance', methods=['GET'])
@requires_roles('Super Admin', 'Manager', 'Worker')
def api_get_balance(customer_id):
    """Gets the live outstanding balance for a customer."""
    try:
        balance = services.get_customer_balance(customer_id)
        return jsonify({'success': True, 'balance': balance}), 200
    except Exception as e:
        return jsonify({'success': False, 'message': 'Error calculating balance.'}), 500

@finance_bp.route('/api/ledgers/pay', methods=['POST'])
@requires_roles('Super Admin', 'Manager')
def api_receive_payment():
    """Records a payment when a customer clears their end-of-month dues."""
    data = request.get_json()
    customer_id = data.get('customer_id')
    amount = data.get('amount')

    if not customer_id or not amount or float(amount) <= 0:
        return jsonify({'success': False, 'message': 'Valid customer ID and positive amount required.'}), 400

    try:
        services.record_ledger_payment(customer_id, amount)
        log_audit(session['user_id'], 'PAYMENT_RECEIVED', f"Collected Rs. {amount} from customer ID {customer_id}")
        return jsonify({'success': True, 'message': 'Payment recorded successfully.'}), 200
    except Exception as e:
        return jsonify({'success': False, 'message': 'Error processing payment.'}), 500

# ==========================================
# NEW ENDPOINTS FOR DETAILS, UPDATE, DELETE & HISTORY
# ==========================================

@finance_bp.route('/api/customers/<int:customer_id>', methods=['PUT', 'DELETE'])
@requires_roles('Super Admin', 'Manager')
def update_delete_customer(customer_id):
    """Updates customer details or soft deletes them."""
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            if request.method == 'PUT':
                data = request.get_json()
                cursor.execute(
                    "UPDATE customers SET full_name = %s, phone_number = %s, address = %s WHERE id = %s",
                    (data['full_name'], data['phone_number'], data['address'], customer_id)
                )
                msg = "Customer updated successfully."
            elif request.method == 'DELETE':
                cursor.execute("UPDATE customers SET is_active = FALSE WHERE id = %s", (customer_id,))
                msg = "Customer deleted successfully."
            connection.commit()
            return jsonify({'success': True, 'message': msg})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500
    finally:
        connection.close()

@finance_bp.route('/api/history/<int:customer_id>', methods=['GET'])
@login_required
def get_khata_history(customer_id):
    """Fetches itemized purchase history based on timeframes."""
    start_date = request.args.get('start_date', '2000-01-01') + " 00:00:00"
    end_date = request.args.get('end_date', '2099-12-31') + " 23:59:59"
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            # Gathers sale details AND a list of products bought in that transaction
            cursor.execute("""
                SELECT s.id as sale_id, s.sale_date, s.total_amount, 
                       GROUP_CONCAT(CONCAT(p.name, ' (x', si.quantity, ')') SEPARATOR '<br>') as items_bought
                FROM sales s
                JOIN sale_items si ON s.id = si.sale_id
                JOIN products p ON si.product_id = p.id
                WHERE s.customer_id = %s AND s.payment_type = 'Monthly Khata'
                AND s.sale_date BETWEEN %s AND %s
                GROUP BY s.id
                ORDER BY s.sale_date DESC
            """, (customer_id, start_date, end_date))
            history = cursor.fetchall()
            
            for row in history:
                if row.get('sale_date'):
                    row['sale_date'] = row['sale_date'].strftime('%Y-%m-%d %I:%M %p')
                    
            return jsonify({'success': True, 'data': history})
    finally:
        connection.close()