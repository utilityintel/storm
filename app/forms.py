from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SelectField, BooleanField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Email, EqualTo, Length

class LoginForm(FlaskForm):
    """
    Form for users to login.
    Mirrors the validation that would be in the Laravel LoginForm service.
    """
    email = StringField(
        'Email',
        validators=[DataRequired(message="Email is required."), Email()]
    )
    password = PasswordField(
        'Password',
        validators=[DataRequired(message="Password is required.")]
    )
    remember_me = BooleanField('Remember Me')
    submit = SubmitField('Sign In')
    
    
class UserProfileForm(FlaskForm):
    """Form for editing a user's profile."""
    firstName = StringField('First Name', validators=[DataRequired()])
    lastName = StringField('Last Name', validators=[DataRequired()])
    companyName = StringField('Company Name', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Email()])
    contact_number = StringField('Phone Number')
    client_id = SelectField('Organisation', coerce=int)
    submit_profile = SubmitField('Submit Changes')

class ChangePasswordForm(FlaskForm):
    """Form for changing a user's password."""
    newPassword = PasswordField('New Password', validators=[
        DataRequired(),
        EqualTo('newPassword_confirmation', message='Passwords must match.')
    ])
    newPassword_confirmation = PasswordField('Confirm New Password', validators=[DataRequired()])
    submit_password = SubmitField('Change Password')
    
class ClientEditForm(FlaskForm):
    """Form for editing a client's details."""
    name = StringField('Company Name', validators=[DataRequired()])
    acc_number = StringField('Account Number')
    account_billing = SelectField(
        'Allow Account Billing',
        choices=[('1', 'Enabled'), ('0', 'Disabled')],
        coerce=int
    )
    address_line_1 = StringField('Address Line 1')
    address_line_2 = StringField('Address Line 2')
    address_city = StringField('City')
    address_county = StringField('County')
    address_postcode = StringField('Postcode', validators=[Length(max=10)])
    submit = SubmitField('Update Client')
    
class SurveyRequestEditForm(FlaskForm):
    """Form for editing a survey/fee proposal request."""
    first_name = StringField('First Name', validators=[DataRequired()])
    last_name = StringField('Last Name', validators=[DataRequired()])
    primary_contact = StringField('Contact No')
    email = StringField('Email', validators=[DataRequired(), Email()])
    account_number = StringField('Account Ref')
    company = StringField('Company', validators=[DataRequired()])
    
    product_id = SelectField('Product', coerce=int, validators=[DataRequired()])
    plan_id = SelectField('Plan', coerce=int, validators=[DataRequired()])

    client = StringField('On behalf of')
    reason = StringField('Reason')
    site_name = StringField('Site Name', validators=[DataRequired()])
    additional_info = TextAreaField('Additional Info')
    amount = StringField('Quoted Fee') # Use StringField to allow for "Quote" text

    submit = SubmitField('Update Request')
    
class SupplierEditForm(FlaskForm):
    """Form for editing a supplier's details."""
    name = StringField('Name', validators=[DataRequired()])
    fullname = StringField('Fullname')
    dispersement_cost = StringField('Disbursement Cost')
    supplier_type_id = SelectField('Supplier Type', coerce=int)
    supplier_lsbud_member = BooleanField('Included in LSBUD')
    notes = TextAreaField('Supplier Notes')
    template = TextAreaField('Supplier Email Template')
    submit = SubmitField('Update Supplier')
    
    

class PlanCreateForm(FlaskForm):
    """Form for creating a new plan/timescale."""
    name = StringField('Name', validators=[DataRequired()])
    timescale = StringField('Timescale', validators=[DataRequired()])
    cost = StringField('Base Cost', validators=[DataRequired()])
    submit = SubmitField('Save New Timescale')