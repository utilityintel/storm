from flask import Blueprint, render_template, request, flash, redirect, current_app, url_for, session
from ..utils.decorators import login_required
from ..forms import UserProfileForm, ChangePasswordForm
from .. import db
from sqlalchemy import text
import hashlib

# Using 'user_admin' to distinguish from public user routes like registration
user_admin_bp = Blueprint('user_admin', __name__, url_prefix='/admin/users')

@user_admin_bp.before_request
@login_required
# TODO: You would also add an admin permission check here, e.g. @admin_required
def before_request():
    """Protects all the user admin routes."""
    pass

@user_admin_bp.route('/<int:user_id>/edit', methods=['GET', 'POST'])
def edit_user(user_id):
    """Displays and handles the user edit page."""

    # --- MOCK DATA (Replace with real database queries) ---
    class User:
        def __init__(self, user_id, user_email, companyname, firstname, lastname, contactnumber, clientid, user_status):
            try:
                self.id = user_id
                self.email = user_email
                self.companyName = companyname
                self.first_name = firstname
                self.last_name = lastname
                self.contact_number = contactnumber
                self.client_id = clientid 
                self.status = user_status# or "Suspended", "Banned"
            except:
                pass
            
    sql = text("""SELECT 
               users.id as user_id, users.email as user_email, clients.name as companyname, 
               users.first_name as firstname, users.last_name as lastname, 
               users.contact_number as contactnumber, 
               users.client_id as clientid, users.status as user_status
        FROM users
        left join clients on users.client_id = clients.id
        WHERE users.id = :user_id;""")
    
    results = db.session.execute(sql, {'user_id': user_id}).mappings().all()
    if not results:
        return "user not found"

    user = User(**results[0])

    client_list = [(1, 'Company A'), (2, 'Company B')] # Fetched from DB
    all_groups = [{'id': 1, 'name': 'Admin'}, {'id': 2, 'name': 'User'}] # Fetched from DB
    user_groups = ['User'] # Names of groups the user is in
    # --- END MOCK DATA ---

    # Create instances of our two forms
    profile_form = UserProfileForm()
    password_form = ChangePasswordForm()

    # Dynamically populate the choices for the organisation dropdown
    profile_form.client_id.choices = client_list

    if request.method == 'POST':
        # Check which form was submitted based on the submit button's name
        if profile_form.submit_profile.data and profile_form.validate():
            # TODO: Process the profile update
            # user.first_name = profile_form.firstName.data
            # ... update other fields ...
            # db.session.commit()
            flash('Profile updated successfully.', 'success')
            return redirect(url_for('user_admin.edit_user', user_id=user.id))
        
        if password_form.submit_password.data and password_form.validate():
            if password_form.newPassword_confirmation.data == password_form.newPassword.data:
                SECRET_KEYWORD = current_app.config['PASSWORDSALT']
                password_sql = text("UPDATE users SET password = :password WHERE id = :user_id")
                
                salted_password = SECRET_KEYWORD + password_form.newPassword.data
                hashed_input_password = hashlib.sha256(salted_password.encode('utf-8')).hexdigest()

                result = db.session.execute(password_sql, {'password': hashed_input_password, 'user_id': user_id})
                db.session.commit()
                if result.rowcount > 0:
                    flash('Profile updated successfully.', 'success')
                else: flash('Error updating password', 'danger')
            flash('Password changed successfully.', 'success')
            return redirect(url_for('user_admin.edit_user', user_id=user.id))

    # For a GET request, populate the form with the user's current data
    profile_form.firstName.data = user.first_name
    profile_form.lastName.data = user.last_name
    profile_form.email.data = user.email
    profile_form.contact_number.data = user.contact_number
    profile_form.client_id.data = user.client_id
    
    context = {
        'user': user,
        'profile_form': profile_form,
        'password_form': password_form,
        'all_groups': all_groups,
        'user_groups': user_groups,
        'is_own_profile': user.email == session.get('user_email'),
        'can_edit_groups': True # TODO: Replace with real permission check
    }

    return render_template('users/edit_user.html', **context)

# TODO: Create placeholder routes for suspend, ban, delete, etc.