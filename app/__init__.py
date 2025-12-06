import os
from datetime import datetime, timedelta
from flask import Flask, render_template, session, g
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text
from dotenv import load_dotenv
from .models import User
from .extensions import db

load_dotenv('/var/www/storm.utilityintel.co.uk/html/.env')
db = SQLAlchemy()

def create_app():
    """
    Construct the core application using the Application Factory pattern.
    """
    # 2. Create the Flask App Instance
    app = Flask(__name__)

    # 3. Load Configuration
    # A SECRET_KEY is required for session management and form security.
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'a-default-secret-key-change-it')

    # Configure the database URI from the .env file, with a fallback to SQLite.
    default_db_path = os.path.join(os.path.dirname(app.instance_path), 'project.db')
    app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', f'sqlite:///{default_db_path}')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['UPLOAD_FOLDER'] = os.getenv('UPLOAD_FOLDER')
    app.config['SEND_GRID'] = os.getenv('SEND_GRID')
    app.config["SESSION_PERMANENT"] = False
    app.config['PERMANENT_SESSION_LIFETIME'] =  timedelta(minutes=60)
    app.config['PASSWORDSALT'] = os.getenv('PASSWORD_SALT')
        
    db.init_app(app)

    # This function runs before every request
    @app.before_request
    def load_logged_in_user():
        user_id = session.get('user_id')
        if user_id is None:
            g.user = None
        else:            
            g.user = db.session.get(User, user_id)
            
    # This makes the 'current_user' variable available in all templates
    @app.context_processor
    def inject_user():
        return {'current_user': g.user}

    with app.app_context():
        # 5. Import and Register Blueprints
        # IMPORTANT: Only import and register blueprints for files you have actually created.
        from .views.session import session_bp
        app.register_blueprint(session_bp)

        # As you create the other view files, you will uncomment these lines.
        # This is the line you need to add/uncomment now:
        from .views.survey import survey_bp
        app.register_blueprint(survey_bp)
        
        # Add the new client blueprint
        from .views.client import client_bp
        app.register_blueprint(client_bp)#
        
        #user blueprints
        from .views.user import user_bp
        app.register_blueprint(user_bp)
        
        from .views.user_admin import user_admin_bp
        app.register_blueprint(user_admin_bp)
        
        from .api import api_bp
        app.register_blueprint(api_bp)
        
        from .views.supplier import supplier_bp
        app.register_blueprint(supplier_bp)
        
        from .views.plans import plan_bp
        app.register_blueprint(plan_bp)
        
        # As you create the other view files, you will uncomment these lines.
        # from .views.user import user_bp, user_standalone_bp
        # app.register_blueprint(user_bp)
        # app.register_blueprint(user_standalone_bp)
        # ... and so on for all your other blueprints.

        # 6. Import and Connect Signals
        from signals import user_logged_in

        def log_user_login(sender, **extra):
            """A listener function for the user_logged_in signal."""
            user_id = extra.get('user_id')
            email = extra.get('email')
            print(f"--- SIGNAL RECEIVED: User logged in (ID: {user_id}, Email: {email}) ---")

        user_logged_in.connect(log_user_login, app)

        # 7. Define Top-Level Routes
        from .utils.decorators import login_required

        @app.route("/")
        @login_required
        def home():
            """The main dashboard page, using raw SQL queries."""
            try:
                # Assumes table names are 'survey_requests' and 'surveys'. Adjust if needed.
                sql_fee_proposals = text("SELECT COUNT(id) FROM survey_requests WHERE status = :status_code AND NOT DELETED")
                fee_proposal_count = db.session.execute(sql_fee_proposals, {'status_code': 25}).scalar_one()

                sql_new_requests = text("SELECT COUNT(id) FROM survey_requests WHERE status = :status_code AND NOT DELETED")
                new_request_count = db.session.execute(sql_new_requests, {'status_code': 50}).scalar_one()

                sql_active_searches = text("SELECT COUNT(id) FROM surveys WHERE status = :status_name AND NOT DELETED")
                active_searches_count = db.session.execute(sql_active_searches, {'status_name': 100}).scalar_one()
                
                one_month_ago = datetime.utcnow() - timedelta(days=30)
                sql_completed_searches = text("SELECT COUNT(id) FROM surveys WHERE status = :status_type AND updated_at > :date_limit AND NOT DELETED")
                completed_searches_count = db.session.execute(
                    sql_completed_searches, 
                    {'status_type': 150, 'date_limit': one_month_ago}
                ).scalar_one()

            except Exception as e:
                # If any SQL query fails, we'll print an error and use default values.
                # This prevents the whole page from crashing if a table doesn't exist yet.
                print(f"ERROR fetching dashboard counts: {e}")
                fee_proposal_count = new_request_count = active_searches_count = completed_searches_count = 'N/A'

            context = {
                'fee_proposal_count': fee_proposal_count,
                'new_request_count': new_request_count,
                'active_searches_count': active_searches_count,
                'completed_searches_count': completed_searches_count
            }
            return render_template('dashboard.html', **context)
            
        # 8. Define Custom CLI Commands
        # This command will only work if you define the tables as SQLAlchemy Models.
        @app.cli.command("create-db")
        def create_db():
            """Creates database tables from SQLAlchemy models."""
            # import app.models  # You would import your models here
            db.create_all()
            print("Database tables created!")

        return app