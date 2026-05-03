# app/modules/inventory/services.py
from app.core.database import execute_query
from datetime import datetime, timedelta

def get_all_products():
    """Fetches all inventory items and joins the supplier name."""
    query = """
        SELECT p.id, p.name, p.formula, p.purchase_price, p.selling_price, 
               p.stock_quantity, p.min_stock_level, p.expiry_date, 
               s.company_name AS supplier_name 
        FROM products p
        LEFT JOIN suppliers s ON p.supplier_id = s.id
        ORDER BY p.name ASC
    """
    return execute_query(query, fetch_all=True)

def add_product(data):
    """Inserts a new medicine into the database."""
    query = """
        INSERT INTO products (name, formula, purchase_price, selling_price, 
                              stock_quantity, min_stock_level, expiry_date, supplier_id) 
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """
    params = (
        data['name'], data.get('formula'), data['purchase_price'], 
        data['selling_price'], data['stock_quantity'], 
        data.get('min_stock_level', 10), data['expiry_date'], 
        data.get('supplier_id')
    )
    execute_query(query, params)

def get_inventory_alerts():
    """Identifies items that are running low or expiring within 60 days."""
    low_stock_query = "SELECT name, stock_quantity, min_stock_level FROM products WHERE stock_quantity <= min_stock_level"
    low_stock_items = execute_query(low_stock_query, fetch_all=True)

    warning_date = (datetime.now() + timedelta(days=60)).strftime('%Y-%m-%d')
    expiry_query = "SELECT name, expiry_date FROM products WHERE expiry_date <= %s"
    expiring_items = execute_query(expiry_query, params=(warning_date,), fetch_all=True)

    return {
        'low_stock_count': len(low_stock_items) if low_stock_items else 0,
        'expiring_count': len(expiring_items) if expiring_items else 0,
        'low_stock_data': low_stock_items,
        'expiring_data': expiring_items
    }

def get_all_suppliers():
    """Fetches the list of active suppliers."""
    query = "SELECT id, company_name, contact_person, phone_number FROM suppliers ORDER BY company_name ASC"
    return execute_query(query, fetch_all=True)