from functools import wraps
from flask import g, session, redirect, url_for, flash, abort

def login_required(f):
    """
    Ensures a user is logged in before accessing a view.
    Redirects to the login page if the user is not authenticated.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # This is a placeholder for your actual authentication check.
        # Typically, you'd check if 'user_id' is in the session.
        if 'user_id' not in session:
            flash('You must be logged in to view this page.', 'warning')
            return redirect(url_for('session.login')) # Redirect to the login route
        return f(*args, **kwargs)
    return decorated_function

# You might also have permission-based decorators
def permission_required(*permission_name):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not session.get('user_permissions') or permission_name not in session['user_permissions']:
                 # In Flask, you'd typically abort with a 403 Forbidden error
                from flask import abort
                abort(403)
            return f(*args, **kwargs)
        return decorator
    return decorator

def roles_required(*roles):
    """
    A decorator that checks if a user has at least one of the specified roles.
    Example Usage:
    @roles_required('Admin', 'Editor')
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # First, ensure the user is logged in.
            if not g.user:
                return redirect(url_for('session.login'))

            # Check if the user has any of the required roles.
            # We use the new helper method we created on the User model.
            if not g.user.has_any_role(*roles):
                # If they have none of the required roles, return a 403 Forbidden error.
                abort(403)
            
            # If they have the required role, proceed with the original function.
            return f(*args, **kwargs)
        return decorated_function
    return decorator