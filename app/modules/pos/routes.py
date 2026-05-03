# app/modules/pos/routes.py
from flask import Blueprint, request, jsonify, render_template, session
from app.core.decorators import login_required, requires_roles
from app.modules.pos import services
from app.modules.audit.services import log_audit
from app.core.database import get_db_connection

pos_bp = Blueprint('pos', __name__, url_prefix='/pos')

@pos_bp.route('/', methods=['GET'])
@login_required
def view_pos_terminal():
    """Renders the cashier checkout screen."""
    return render_template('pos/checkout.html')

@pos_bp.route('/api/checkout', methods=['POST'])
@requires_roles('Super Admin', 'Manager', 'Worker')
def api_checkout():
    """Processes a completed cart from the frontend."""
    data = request.get_json()
    
    cart_items = data.get('cart', [])
    payment_type = data.get('payment_type') 
    total_amount = data.get('total_amount')
    customer_id = data.get('customer_id') 
    account_id = data.get('account_id')
    transaction_reference = data.get('transaction_reference')

    if not cart_items or not payment_type or total_amount is None:
        return jsonify({'success': False, 'message': 'Invalid checkout data.'}), 400

    if payment_type == 'Monthly Khata' and not customer_id:
        return jsonify({'success': False, 'message': 'A registered customer must be selected for Khata purchases.'}), 400

    try:
        sale_id = services.process_checkout(
            user_id=session['user_id'],
            cart_items=cart_items,
            payment_type=payment_type,
            total_amount=total_amount,
            customer_id=customer_id,
            account_id=account_id,
            transaction_reference=transaction_reference
        )
        
        log_audit(
            session['user_id'], 
            'SALE_PROCESSED', 
            f"Processed {payment_type} sale #{sale_id} for Rs. {total_amount}"
        )
        
        return jsonify({'success': True, 'message': 'Sale completed successfully.', 'sale_id': sale_id}), 200
        
    except ValueError as ve:
        return jsonify({'success': False, 'message': str(ve)}), 400
    except Exception as e:
        print("Checkout Error:", e) 
        return jsonify({'success': False, 'message': 'An internal error occurred processing the sale.'}), 500

@pos_bp.route('/receipt/<int:sale_id>', methods=['GET'])
@login_required
def view_receipt(sale_id):
    """Fetches a specific sale directly from the DB to bypass helper function bugs."""
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            # FIXED: Added pa.account_number to the SELECT statement
            cursor.execute("""
                SELECT s.id, s.total_amount, s.payment_type, s.sale_date,
                       s.transaction_reference,
                       pa.account_name as digital_account_name, 
                       pa.account_number as digital_account_number,
                       u.full_name as cashier_name, 
                       c.full_name as customer_name
                FROM sales s
                LEFT JOIN users u ON s.user_id = u.id
                LEFT JOIN customers c ON s.customer_id = c.id
                LEFT JOIN pharmacy_accounts pa ON s.account_id = pa.id
                WHERE s.id = %s
            """, (sale_id,))
            sale = cursor.fetchone()

            if not sale:
                return f"<h2>Database Error</h2><p>Receipt #{sale_id} not found.</p>", 404

            if sale.get('sale_date'):
                sale['formatted_date'] = sale['sale_date'].strftime('%d/%m/%Y %I:%M %p')
            else:
                sale['formatted_date'] = "Just Now"

            cursor.execute("""
                SELECT p.name, si.quantity, si.price_at_sale, (si.quantity * si.price_at_sale) as subtotal
                FROM sale_items si
                JOIN products p ON si.product_id = p.id
                WHERE si.sale_id = %s
            """, (sale_id,))
            items = cursor.fetchall()

        return render_template('pos/receipt.html', sale=sale, items=items)
    except Exception as e:
        return f"<h2>Python Crash Report</h2><p style='color:red;'>{str(e)}</p>", 500
    finally:
        connection.close()

@pos_bp.route('/api/account-balances', methods=['GET'])
@login_required
def get_account_balances():
    """Calculates total sales grouped by receiving account for today."""
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            query = """
                SELECT 
                    COALESCE(pa.account_name, s.payment_type) as account_name,
                    COUNT(s.id) as total_transactions,
                    SUM(s.total_amount) as total_collected
                FROM sales s
                LEFT JOIN pharmacy_accounts pa ON s.account_id = pa.id
                WHERE DATE(s.sale_date) = CURDATE()
                GROUP BY account_name
                ORDER BY total_collected DESC
            """
            cursor.execute(query)
            balances = cursor.fetchall()
            return jsonify({'success': True, 'data': balances})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500
    finally:
        connection.close()

@pos_bp.route('/api/pharmacy-accounts', methods=['GET'])
@login_required
def get_pharmacy_accounts():
    """Fetches all active pharmacy bank/digital accounts for the POS dropdown."""
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT id, account_name, account_number, account_type FROM pharmacy_accounts WHERE is_active = TRUE")
            accounts = cursor.fetchall()
            return jsonify({'success': True, 'data': accounts})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500
    finally:
        connection.close()