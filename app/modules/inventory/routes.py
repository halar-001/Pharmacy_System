# app/modules/inventory/routes.py
from flask import Blueprint, request, jsonify, render_template, session
from app.core.decorators import login_required, requires_roles
from app.modules.inventory import services
from app.modules.audit.services import log_audit

inventory_bp = Blueprint('inventory', __name__, url_prefix='/inventory')

# --- HTML Render Routes ---

@inventory_bp.route('/', methods=['GET'])
@login_required
def view_inventory():
    """Renders the main inventory data table UI."""
    return render_template('inventory/list.html')

@inventory_bp.route('/add', methods=['GET'])
@requires_roles('Super Admin', 'Manager')
def add_inventory_item():
    """Renders the UI form to add a new medicine."""
    return render_template('inventory/add_edit.html')

@inventory_bp.route('/suppliers', methods=['GET'])
@requires_roles('Super Admin', 'Manager')
def view_suppliers():
    """Renders the supplier management UI."""
    return render_template('inventory/suppliers.html')

# --- API Endpoints ---

@inventory_bp.route('/api/products', methods=['GET'])
@login_required
def api_get_products():
    """Returns all products in JSON format for the frontend table."""
    products = services.get_all_products()
    return jsonify({'success': True, 'data': products}), 200

@inventory_bp.route('/api/products', methods=['POST'])
@requires_roles('Super Admin', 'Manager')
def api_add_product():
    """Handles submission of a new medicine."""
    data = request.get_json()
    
    # 1. Validation for missing fields
    required = ['name', 'purchase_price', 'selling_price', 'stock_quantity', 'expiry_date']
    if not all(k in data for k in required):
        return jsonify({'success': False, 'message': 'Missing required fields.'}), 400

    # 2. NEW: Validation against negative numbers
    try:
        if float(data['purchase_price']) < 0 or float(data['selling_price']) < 0:
            return jsonify({'success': False, 'message': 'Prices cannot be negative.'}), 400
        if int(data['stock_quantity']) < 0:
            return jsonify({'success': False, 'message': 'Stock quantity cannot be negative.'}), 400
    except ValueError:
        return jsonify({'success': False, 'message': 'Invalid number format provided.'}), 400

    # 3. Save to database
    try:
        services.add_product(data)
        log_audit(session['user_id'], 'ADD_STOCK', f"Added new product: {data['name']}")
        return jsonify({'success': True, 'message': 'Product added successfully.'}), 201
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@inventory_bp.route('/api/alerts', methods=['GET'])
@login_required
def api_get_alerts():
    """Returns low stock and expiry warnings for the dashboard."""
    alerts = services.get_inventory_alerts()
    return jsonify({'success': True, 'data': alerts}), 200

@inventory_bp.route('/api/suppliers', methods=['GET'])
@requires_roles('Super Admin', 'Manager')
def api_get_suppliers():
    """Returns all suppliers in JSON format."""
    suppliers = services.get_all_suppliers()
    return jsonify({'success': True, 'data': suppliers}), 200