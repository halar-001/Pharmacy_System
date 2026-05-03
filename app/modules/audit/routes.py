# app/modules/audit/routes.py
from werkzeug.security import check_password_hash
from flask import Blueprint, render_template, jsonify, Response, session, request
from app.core.database import execute_query
from app.core.decorators import requires_roles, login_required

audit_bp = Blueprint('audit', __name__, url_prefix='/audit')

@audit_bp.route('/', methods=['GET'])
@requires_roles('Super Admin')
def view_audit_dashboard():
    """Renders the HTML page for the audit viewer."""
    return render_template('finance/reports.html') # We will build this HTML later

@audit_bp.route('/api/logs', methods=['GET'])
@requires_roles('Super Admin')
def api_get_logs():
    """Fetches ONLY today's logs and includes the user's full name, username, and role."""
    from datetime import datetime, timedelta
    
    # Get strictly today's date in PKT
    pkt_today = (datetime.utcnow() + timedelta(hours=5)).strftime('%Y-%m-%d')

    # ADDED: u.username is back in the SELECT list!
    query = """
        SELECT a.id, u.full_name, u.username, u.role, a.action_type, a.description, 
               DATE_FORMAT(a.timestamp, '%%d/%%m/%%Y, %%h:%%i:%%s') AS formatted_time 
        FROM audit_logs a 
        LEFT JOIN users u ON a.user_id = u.id 
        WHERE DATE(a.timestamp) = %s
        ORDER BY a.timestamp DESC
    """
    logs = execute_query(query, params=(pkt_today,), fetch_all=True)
    return jsonify({'success': True, 'data': logs}), 200

@audit_bp.route('/api/download', methods=['GET'])
@requires_roles('Super Admin')
def download_logs():
    """Generates a downloadable .txt file filtered by a specific date range."""
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')

    if not start_date or not end_date:
        return "Start date and end date are required.", 400

    start_datetime = f"{start_date} 00:00:00"
    end_datetime = f"{end_date} 23:59:59"

    query = """
        SELECT a.id, u.username, a.action_type, a.description, a.timestamp 
        FROM audit_logs a 
        LEFT JOIN users u ON a.user_id = u.id 
        WHERE a.timestamp BETWEEN %s AND %s
        ORDER BY a.timestamp ASC
    """
    logs = execute_query(query, params=(start_datetime, end_datetime), fetch_all=True)
    
    content = "PHARMACY SYSTEM AUDIT LOGS REPORT\n"
    content += "="*60 + "\n"
    content += f"Report Period: {start_date} to {end_date}\n"
    from datetime import datetime
    content += f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
    content += f"Total Records Found: {len(logs)}\n"
    content += "="*60 + "\n\n"
    
    for log in logs:
        user = log['username'] or 'System'
        content += f"[{log['timestamp']}] USER: {user} | ACTION: {log['action_type']} | DETAILS: {log['description']}\n"
    
    filename = f"audit_logs_{start_date}_to_{end_date}.txt"
    
    return Response(
        content,
        mimetype="text/plain",
        headers={"Content-Disposition": f"attachment;filename={filename}"}
    )
    
@audit_bp.route('/api/clear', methods=['POST']) # Changed to POST to securely accept the password
@requires_roles('Super Admin')
def clear_logs():
    """Requires the admin's password to delete all audit logs."""
    data = request.get_json()
    provided_password = data.get('password') if data else None

    if not provided_password:
        return jsonify({'success': False, 'message': 'Password is required to perform this action.'}), 400

    # Fetch the logged-in admin's current password hash from the database
    user = execute_query("SELECT password_hash FROM users WHERE id = %s", params=(session['user_id'],), fetch_one=True)
    
    # Check if the typed password matches the database
    if not user or not check_password_hash(user['password_hash'], provided_password):
        return jsonify({'success': False, 'message': 'Incorrect password. Access denied.'}), 403

    # If the password is correct, wipe the database
    try:
        execute_query("DELETE FROM audit_logs")
        log_audit(session['user_id'], 'CLEAR_LOGS', "Super Admin authenticated and cleared all system audit logs.")
        return jsonify({'success': True, 'message': 'Authentication successful. Logs cleared.'}), 200
    except Exception as e:
        return jsonify({'success': False, 'message': 'Failed to clear logs.'}), 500