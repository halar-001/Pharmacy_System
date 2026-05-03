# app/modules/auth/routes.py
from flask import Blueprint, request, jsonify, session
from app.core.database import execute_query
from app.core.security import verify_password
from app.modules.audit.services import log_audit

auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')

@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')

    if not username or not password:
        return jsonify({'success': False, 'message': 'Username and password are required.'}), 400

    # Fetch the user from the database
    query = "SELECT id, full_name, username, password_hash, role FROM users WHERE username = %s AND is_active = TRUE"
    user = execute_query(query, params=(username,), fetch_one=True)

    # Validate password hash
    if user and verify_password(user['password_hash'], password):
        # Establish secure session
        session['user_id'] = user['id']
        session['role'] = user['role']
        session['username'] = user['username']
        session['full_name'] = user['full_name']
        
        # Automatically record the login in the database
        log_audit(user['id'], 'LOGIN', f"{user['full_name']} logged into the system.")
        
        return jsonify({
            'success': True, 
            'message': 'Login successful.',
            'user': {
                'name': user['full_name'], 
                'role': user['role']
            }
        }), 200
        
    return jsonify({'success': False, 'message': 'Invalid credentials or inactive account.'}), 401

@auth_bp.route('/logout', methods=['POST'])
def logout():
    if 'user_id' in session:
        # Record the logout before clearing session data
        log_audit(session['user_id'], 'LOGOUT', f"{session.get('full_name')} logged out.")
        session.clear()
        
    return jsonify({'success': True, 'message': 'Logged out successfully.'}), 200

from app.core.decorators import requires_roles, login_required
from app.core.security import hash_password
from flask import render_template

# --- Staff Management Routes (Super Admin Only) ---

@auth_bp.route('/staff', methods=['GET'])
@requires_roles('Super Admin')
def view_staff():
    """Renders the UI to manage managers and cashiers."""
    return render_template('auth/staff.html')

@auth_bp.route('/users', methods=['GET'])
@requires_roles('Super Admin')
def api_get_users():
    """Fetches a list of all system users."""
    query = "SELECT id, full_name, username, role, is_active FROM users ORDER BY role ASC"
    users = execute_query(query, fetch_all=True)
    return jsonify({'success': True, 'data': users}), 200

@auth_bp.route('/users', methods=['POST'])
@requires_roles('Super Admin')
def api_add_user():
    """Creates a new Manager or Worker account."""
    data = request.get_json()
    
    required = ['full_name', 'username', 'password', 'role']
    if not all(k in data for k in required):
        return jsonify({'success': False, 'message': 'All fields are required.'}), 400

    # Ensure the username isn't already taken
    check_query = "SELECT id FROM users WHERE username = %s"
    if execute_query(check_query, params=(data['username'],), fetch_one=True):
        return jsonify({'success': False, 'message': 'Username already exists.'}), 400

    try:
        secure_password = hash_password(data['password'])
        query = """
            INSERT INTO users (full_name, username, password_hash, role) 
            VALUES (%s, %s, %s, %s)
        """
        execute_query(query, params=(data['full_name'], data['username'], secure_password, data['role']))
        
        log_audit(session['user_id'], 'ADD_USER', f"Created {data['role']} account for {data['full_name']}")
        return jsonify({'success': True, 'message': 'Staff member added successfully.'}), 201
    except Exception as e:
        return jsonify({'success': False, 'message': 'Database error occurred.'}), 500
    
    
@auth_bp.route('/users/<int:target_user_id>/toggle', methods=['POST'])
@requires_roles('Super Admin')
def api_toggle_user_status(target_user_id):
    """Toggles a user's account between Active (1) and Suspended (0)."""
    # Prevent the admin from suspending themselves
    if target_user_id == session['user_id']:
        return jsonify({'success': False, 'message': 'You cannot suspend your own account.'}), 400

    try:
        # Fetch their current status
        user = execute_query("SELECT full_name, is_active FROM users WHERE id = %s", params=(target_user_id,), fetch_one=True)
        if not user:
            return jsonify({'success': False, 'message': 'User not found.'}), 404

        # Flip the boolean status (If 1 make 0, if 0 make 1)
        new_status = not user['is_active']
        execute_query("UPDATE users SET is_active = %s WHERE id = %s", params=(new_status, target_user_id))
        
        # Log the action in the Audit Trail
        action_text = 'ACTIVATED' if new_status else 'SUSPENDED'
        log_audit(session['user_id'], 'USER_STATUS_CHANGE', f"Account {action_text} for {user['full_name']}")

        return jsonify({'success': True, 'message': f"User {action_text.lower()}."}), 200
    except Exception as e:
        return jsonify({'success': False, 'message': 'Error updating user status.'}), 500
    
# -- UPDATION --
@auth_bp.route('/users/<int:target_user_id>', methods=['PUT'])
@requires_roles('Super Admin')
def api_update_user(target_user_id):
    """Updates an existing user's details and optionally their password."""
    data = request.get_json()
    
    if not data.get('full_name') or not data.get('username') or not data.get('role'):
        return jsonify({'success': False, 'message': 'Name, username, and role are required.'}), 400

    try:
        # If the admin typed a new password, hash it and update it
        if data.get('password'):
            secure_password = hash_password(data['password'])
            query = "UPDATE users SET full_name=%s, username=%s, role=%s, password_hash=%s WHERE id=%s"
            execute_query(query, params=(data['full_name'], data['username'], data['role'], secure_password, target_user_id))
        else:
            # If the password field is blank, just update their details
            query = "UPDATE users SET full_name=%s, username=%s, role=%s WHERE id=%s"
            execute_query(query, params=(data['full_name'], data['username'], data['role'], target_user_id))

        log_audit(session['user_id'], 'UPDATE_USER', f"Updated account details for {data['username']}")
        return jsonify({'success': True, 'message': 'User updated successfully.'}), 200
    except Exception as e:
        return jsonify({'success': False, 'message': 'Database error. The username might already be taken by someone else.'}), 500

