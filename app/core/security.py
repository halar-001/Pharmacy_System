# app/core/security.py
from werkzeug.security import generate_password_hash, check_password_hash

def hash_password(password):
    """Hashes a plain text password for database storage."""
    return generate_password_hash(password)

def verify_password(hashed_password, plain_password):
    """Compares a plain text password against the stored hash."""
    return check_password_hash(hashed_password, plain_password)

from datetime import datetime, timedelta
from app.core.database import execute_query

def log_audit(user_id, action_type, description):
    """
    Logs user actions securely with a strict local timezone override.
    """
    from datetime import datetime, timedelta
    from app.core.database import execute_query
    
    # Force Pakistan Standard Time (UTC + 5)
    pkt_time = datetime.utcnow() + timedelta(hours=5)
    formatted_time = pkt_time.strftime('%Y-%m-%d %H:%M:%S')

    query = """
        INSERT INTO audit_logs (user_id, action_type, description, timestamp)
        VALUES (%s, %s, %s, %s)
    """
    execute_query(query, params=(user_id, action_type, description, formatted_time))