# setup_admin.py
from app import create_app
from app.core.database import execute_query
from app.core.security import hash_password

# Initialize the app to load database configurations
app = create_app()

with app.app_context():
    # 1. Define the plain text password you want to use
    plain_text_password = 'admin123'
    
    # 2. Securely hash it using the core security module
    secure_hash = hash_password(plain_text_password)
    
    # 3. Insert or update the admin user in the database
    query = """
        INSERT INTO users (full_name, username, password_hash, role) 
        VALUES ('System Owner', 'admin', %s, 'Super Admin')
        ON DUPLICATE KEY UPDATE password_hash = %s;
    """
    execute_query(query, params=(secure_hash, secure_hash))
    
    print(f"\nSuccess! You can now log in with:")
    print(f"Username: admin")
    print(f"Password: {plain_text_password}\n")