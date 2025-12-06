from flask import (
    Blueprint, render_template, request, redirect, url_for, flash, session
)
# Assuming you have a User model defined elsewhere (e.g., in app/models.py)
# from ..models import User 
# from werkzeug.security import check_password_hash
from ..forms import LoginForm
from .. import db
from signals import user_logged_in
from sqlalchemy import text
import hashlib
import os

session_bp = Blueprint('session', __name__)

@session_bp.route('/login', methods=['GET', 'POST'])
def login():
    """
    Handles both displaying the login form (GET) and processing the
    login attempt (POST).
    Corresponds to SessionController@create and SessionController@store.
    """
    # If user is already logged in, redirect them to the home page.
    # This mirrors the Sentry::check() logic in create().
    if 'user_id' in session:
        return redirect(url_for('home')) # Assumes a 'home' blueprint/route exists

    form = LoginForm()

    # This block handles the POST request, mirroring store()
    if form.validate_on_submit():
        try:
        # This is where the logic from the PHP `loginForm->save()` method goes.
        # It finds the user and validates their password.
        
        # --- Placeholder for your user authentication logic ---
        # In a real app, you would do this:
        # user = User.query.filter_by(email=form.email.data).first()
        # if user and check_password_hash(user.password_hash, form.password.data):
        
        # For demonstration, let's use a dummy check:
        # Example: hashed password for 'password' using werkzeug.security.generate_password_hash
            user_sql = text("SELECT id, first_name, last_name, email, password FROM `users` WHERE email = :email")
            db_user = db.session.execute( user_sql, {'email': form.email.data}).mappings().first()
        
            if not db_user:
                flash('User name not found.', 'danger')

            # Check if the email matches and the SHA-256 hash of the entered password matches the stored hash
            # Add a secret keyword/salt to the password before hashing
            SECRET_KEYWORD =  os.getenv('PASSWORD_SALT')
            salted_password = SECRET_KEYWORD + form.password.data
            hashed_input_password = hashlib.sha256(salted_password.encode('utf-8')).hexdigest()

            if form.email.data.upper() == db_user['email'].upper() and db_user['password'] == hashed_input_password:
                # --- Authentication Successful ---
                session['user_id'] = db_user['id']  # Use the actual user id from the database
                session['user_email'] = db_user['email']
                session['first_name'] = db_user['first_name']
                session['last_name'] = db_user['last_name']

                # Fire the 'user.login' event using our signal
                user_logged_in.send(
                'app',
                user_id=session['user_id'],
                email=session['user_email'],
                first_name=session.get('first_name'),
                last_name=session.get('last_name')
                )

                flash('You have been successfully logged in.', 'success')
                return redirect(url_for('home'))
            else:
                flash('Invalid email or password.', 'danger')
                
        except Exception as e:
            flash(f"something went wrong attempting to log you in, the error was: {e}", "danger")

    # This handles the GET request, mirroring create()
    # It also handles the failed POST attempt, re-rendering the form with errors.
    return render_template('sessions/login.html', title='Sign In', form=form)


@session_bp.route('/logout')
def logout():
    """
    Logs the user out by clearing the session.
    Corresponds to SessionController@destroy.
    """
    # Remove user data from the session
    session.pop('user_id', None)
    session.pop('user_email', None)
    
    flash('You have been logged out.', 'info')
    return redirect(url_for('session.login'))