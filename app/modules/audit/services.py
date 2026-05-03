# app/modules/audit/services.py
from app.core.database import execute_query

def log_audit(user_id, action_type, description):
    """
    Universally records an action in the database.
    Action types should be standardized (e.g., 'LOGIN', 'SALE', 'ADD_STOCK').
    """
    query = """
        INSERT INTO audit_logs (user_id, action_type, description) 
        VALUES (%s, %s, %s)
    """
    execute_query(query, params=(user_id, action_type, description))