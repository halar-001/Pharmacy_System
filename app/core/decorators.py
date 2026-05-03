# app/core/decorators.py
from functools import wraps
from flask import session, jsonify, request, redirect, url_for

def login_required(f):
    """Ensures a user is logged in before accessing a route."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            if request.is_json:
                return jsonify({'success': False, 'message': 'Authentication required'}), 401
            return redirect('/login') # Redirects to login page if accessing via browser
        return f(*args, **kwargs)
    return decorated_function

def requires_roles(*roles):
    """Ensures the logged-in user has the specific role needed."""
    def wrapper(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session:
                return jsonify({'success': False, 'message': 'Authentication required'}), 401
            if session.get('role') not in roles:
                return jsonify({'success': False, 'message': 'Permission denied.'}), 403
            return f(*args, **kwargs)
        return decorated_function
    return wrapper