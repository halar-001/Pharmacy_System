# app/modules/finance/services.py
from app.core.database import execute_query, get_db_connection

def get_all_customers():
    """Fetches all registered neighborhood customers and their credit limits."""
    query = "SELECT id, full_name, phone_number, address, credit_limit FROM customers ORDER BY full_name ASC"
    return execute_query(query, fetch_all=True)

def add_customer(data):
    """Registers a new customer for the Khata system."""
    query = """
        INSERT INTO customers (full_name, phone_number, address, credit_limit) 
        VALUES (%s, %s, %s, %s)
    """
    params = (
        data['full_name'], data.get('phone_number'), 
        data.get('address'), data.get('credit_limit', 0.00)
    )
    execute_query(query, params)

def get_customer_balance(customer_id):
    """Calculates the current outstanding balance for a specific customer."""
    query = """
        SELECT 
            SUM(CASE WHEN transaction_type = 'Credit Purchase' THEN amount ELSE 0 END) AS total_credit,
            SUM(CASE WHEN transaction_type = 'Payment Cleared' THEN amount ELSE 0 END) AS total_paid
        FROM credit_ledgers
        WHERE customer_id = %s
    """
    result = execute_query(query, params=(customer_id,), fetch_one=True)
    
    total_credit = result.get('total_credit') or 0.00
    total_paid = result.get('total_paid') or 0.00
    
    return float(total_credit) - float(total_paid)

def record_ledger_payment(customer_id, amount):
    """Logs an end-of-month payment, reducing the customer's outstanding debt."""
    query = """
        INSERT INTO credit_ledgers (customer_id, transaction_type, amount) 
        VALUES (%s, 'Payment Cleared', %s)
    """
    execute_query(query, params=(customer_id, amount))