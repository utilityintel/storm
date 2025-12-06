from .extensions import db
from datetime import datetime

class ResponseAttachment(db.Model):
    __tablename__ = 'survey_response_attachments'

    id = db.Column(db.Integer, primary_key=True)
    survey_response_id = db.Column(db.Integer, nullable=False)
    supplier_id = db.Column(db.Integer, nullable=False)
    user_id = db.Column(db.Integer, nullable=True)

    file_path = db.Column(db.String(500), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    normalised_filename = db.Column(db.String(255), nullable=False)
    
    type = db.Column(db.String(100), nullable=False)
    size = db.Column(db.Integer, nullable=False)
    
    order = db.Column(db.Integer, default = 100)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow)
    
# This is an "association table" for the many-to-many relationship
user_roles = db.Table('user_roles',
    db.Column('user_id', db.Integer, db.ForeignKey('users.id'), primary_key=True),
    db.Column('role_id', db.Integer, db.ForeignKey('roles.id'), primary_key=True)
)

class Role(db.Model):
    __tablename__ = 'roles'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)

    def __repr__(self):
        return f'<Role {self.name}>'


class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    first_name = db.Column(db.String(150))
    last_name = db.Column(db.String(150))
    client_id = db.Column(db.Integer)
    roles = db.relationship('Role', secondary=user_roles,
                            lazy='subquery', backref=db.backref('users', lazy=True))
    def roles_assigned(self):
        return self.roles
    def has_role(self, role_name):
        """Checks if a user has a specific single role."""
        for role in self.roles:
            if role.name == role_name:
                return True
        return False
        
    def has_any_role(self, *role_names):
        """Checks if a user has any of the roles in a given list."""
        user_roles = {role.name for role in self.roles}
        required_roles = set(role_names)
        # Return True if there is any overlap between the user's roles and the required roles
        return not user_roles.isdisjoint(required_roles)