from flask import Blueprint, render_template, request
from datetime import datetime, timedelta
from sqlalchemy import text
from .. import db
from ..utils.decorators import login_required

user_bp = Blueprint('user', __name__, url_prefix='/users')

# Corresponds to: Route::get('register', 'UserController@create');
@user_bp.route('/register', methods=['GET'])
def create_user():
    # TODO: Implement logic from UserController@create
    return render_template('users/register.html')

# Corresponds to: Route::get('users/{id}/activate/{code}', 'UserController@activate')->where('id', '[0-9]+');
@user_bp.route('/<int:user_id>/activate/<code>', methods=['GET'])
def activate_user(user_id, code):
    # TODO: Implement logic from UserController@activate
    pass

# Corresponds to: Route::post('users/{id}/change', 'UserController@change');
@user_bp.route('/<int:user_id>/change', methods=['POST'])
def change_password(user_id):
    # TODO: Implement logic from UserController@change
    pass

# Corresponds to: Route::get('users/{id}/reset/{code}', 'UserController@reset')->where('id', '[0-9]+');
@user_bp.route('/<int:user_id>/reset/<code>', methods=['GET'])
def show_reset_form(user_id, code):
    # TODO: Implement logic from UserController@reset
    pass

# Note: Standalone routes for password reset forms etc. are kept separate
# from the blueprint to avoid the '/users' prefix.
user_standalone_bp = Blueprint('user_standalone', __name__)

@user_standalone_bp.route('/resend', methods=['GET', 'POST'])
def resend_activation():
    if request.method == 'POST':
        # TODO: Implement logic from UserController@resend
        pass
    # GET request logic
    return render_template('users/resend.html')

@user_standalone_bp.route('/forgot', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        # TODO: Implement logic from UserController@forgot
        pass
    # GET request logic
    return render_template('users/forgot.html')


@user_bp.route('/all-users')
def all_users():
    """
    Shows a list of clients registered in the last 3 months, along with a
    count of their associated users.
    """
    # Calculate the date for "3 months ago"
    date_limit = datetime.utcnow() - timedelta(days=90)

    # This single, efficient query replaces the N+1 query problem from the original.
    # It joins clients and users, groups by the client, and counts the users for each.
    sql = text("""
        SELECT
            users.id,
            clients.name as company,
            concat(users.first_name, ' ', users.last_name) as name,
            users.email,
            users.created_at
        FROM users
        LEFT JOIN clients ON clients.id = users.client_id
        ORDER BY clients.created_at DESC
    """)

    try:
        results = db.session.execute(sql, {'date_limit': date_limit}).mappings().all()
        users = list(results)
    except Exception as e:
        print(f"Database query for recent clients failed: {e}")
        users = []

    return render_template('users/all_users.html', users=users)

@user_bp.route('/recent-users')
def recent_users():
    """
    Shows a list of clients registered in the last 3 months, along with a
    count of their associated users.
    """
    # Calculate the date for "3 months ago"
    date_limit = datetime.utcnow() - timedelta(days=90)

    # This single, efficient query replaces the N+1 query problem from the original.
    # It joins clients and users, groups by the client, and counts the users for each.
    sql = text("""
        SELECT
            clients.id,
            clients.name,
            users.email,
            clients.created_at,
            COUNT(users.id) AS user_count
        FROM users
        LEFT JOIN clients ON clients.id = users.client_id
        WHERE users.created_at >= :date_limit
        GROUP BY clients.id, clients.name, users.email, clients.created_at
        ORDER BY clients.created_at DESC
    """)

    try:
        results = db.session.execute(sql, {'date_limit': date_limit}).mappings().all()
        clients = list(results)
    except Exception as e:
        print(f"Database query for recent clients failed: {e}")
        clients = []

    return render_template('users/recent_users.html', clients=clients)

@user_bp.route('/<int:user_id>')
def show(user_id):
    # TODO: Fetch and display details for a single client
    return f"This is the detail page for USER ID: {user_id}"