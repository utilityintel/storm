from datetime import datetime, timedelta
from sqlalchemy import text
from .. import db
from ..utils.decorators import login_required
from flask import Blueprint, render_template, request, flash, redirect, url_for
from ..forms import ClientEditForm 

client_bp = Blueprint(
    'client', 
    __name__, 
    url_prefix='/clients' # All routes in this file will be prefixed with /clients
)

@client_bp.before_request
@login_required
def before_request():
    """Protects all the client routes."""
    pass

@client_bp.route('/recent-clients')
def recent_clients():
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
            clients.created_at,
            COUNT(DISTINCT users.id) AS users,
            COUNT(DISTINCT surveys.id) AS surveys,
            COUNT(CASE WHEN surveys.status = 50 THEN 1 END) AS requests
            
        FROM clients
        LEFT JOIN users on clients.id = users.client_id
        LEFT JOIN surveys on surveys.client_id = clients.id
        WHERE clients.created_at >= :date_limit
        GROUP BY clients.id, clients.name, clients.created_at
        ORDER BY clients.created_at DESC
    """)

    try:
        results = db.session.execute(sql, {'date_limit': date_limit}).mappings().all()
        clients = list(results)
    except Exception as e:
        print(f"Database query for recent clients failed: {e}")
        clients = []

    return render_template('clients/recent_clients.html', clients=clients)


@client_bp.route('/all-clients')
def all_clients():
    """
    Shows a list of clients registered in the last 3 months, along with a
    count of their associated users.
    """

    sql = text("""SELECT
                    clients.id,
                    clients.name,
                    clients.created_at,
                    COUNT(DISTINCT users.id) AS users,
                    COUNT(DISTINCT surveys.id) AS surveys,
                    COUNT(CASE WHEN survey_requests.status = 50 THEN 1 END) AS requests

                FROM clients
                LEFT JOIN users on clients.id = users.client_id
                LEFT JOIN surveys on surveys.client_id = clients.id
                LEFT JOIN survey_requests on survey_requests.client = clients.id
                GROUP BY clients.id, clients.name, clients.created_at
                ORDER BY clients.Name;""")

    try:
        results = db.session.execute(sql).mappings().all()
        clients = list(results)
    except Exception as e:
        print(f"Database query for recent clients failed: {e}")
        clients = []

    return render_template('clients/all_clients.html', clients=clients)

@client_bp.route('/<int:client_id>')
def show(client_id):
    """Shows a detailed dashboard for a single client."""

    class Users:
        def __init__(self, user_id, first_name, last_name, email, lastlogin):
            try:
                self.userid = user_id
                self.first_name = first_name
                self.last_name = last_name
                self.email = email
                self.logged_in = lastlogin
            except:
                pass
            
        def getUsers():
            sql = text("""SELECT          
                            users.id as user_id,
                            users.first_name,
                            users.last_name,
                            users.email,
                            users.last_login as lastlogin
                        FROM users
                        Inner join clients on clients.id = users.client_id
                        WHERE clients.id = :client_id;""")
            
            userResults = db.session.execute(sql, {'client_id': client_id}).mappings().all()
            return [Users(**row) for row in userResults]
        

    class Surveys:
        def __init__(self, id, reference, site_name, company, first_name, last_name, primary_contact, total = 0, responses= 0):
            self.id = id
            self.reference = reference
            self.site_name = site_name
            self.company = company
            self.first_name = first_name
            self.last_name = last_name
            self.primary_contact = primary_contact
            self.response = total
            self.toatal = responses
            self.progress = str(responses) + "/" + str(total)
            
        
        client_surveys = text("")
        
        def get_customer_surveys_requests(status):
            sql = text("""select
                                id,
                                client_ref as reference,
                                site_name,
                                company,
                                first_name,
                                last_name,
                                primary_contact
                            from survey_requests
                            WHERE client = :c_id
                            AND status = :status
                            AND NOT Deleted""")    

            client_survey_list = db.session.execute(sql, {'c_id': client_id, 'status': status}).mappings().all()
            
            return [Surveys(**row) for row in client_survey_list]
        
                
        def get_customer_activesurveys(status):
            sql = text("""select
                                  s.id,
                                s.reference as reference,
                                s.site_name,
                                s.company,
                                s.first_name,
                                s.last_name,
                                s.primary_contact,
                                ifnull(count(sr.supplier_id),0) as total, ifnull(count(CASE WHEN sr.status > 200 THEN 1 END),0) as responses
                            from surveys s
                            LEFT JOIN survey_responses sr
                                ON sr.survey_id = s.id
                            WHERE client = :c_id
                            AND s.status = :status
                            AND NOT s.Deleted
                            GROUP BY s.id""")    

            client_survey_list = db.session.execute(sql, {'c_id': client_id, 'status': status}).mappings().all()
            
            return [Surveys(**row) for row in client_survey_list]
        
    class CompletedSurveys:
        def __init__(self):
            self.id = 18700
            self.reference = "UILS123"
            self.site_name = "Compoleted Site"
            self.company = "Test Company"
            self.first_name = "John"
            self.last_name = "Smith"
            self.primary_contact = "01234567890"
            self.completed_actions = self.completed_responses()
            self.responses_received = self.responses()
        
        def completed_responses(self): return 8
        def responses(self): return [1]*10 # Mock 10 responses

    class Client:
        id = client_id
        name = f"Client {client_id} Name"
        active = 1 # 1 for active, 0 for archived
        acc_number = f"ACC{client_id}"
        address_line_1 = "123 Test Street"
        address_line_2 = "Testville"
        address_city = "Testford"
        address_county = "Testshire"
        address_postcode = "TE57 1NG"
        account_billing = 1
        users = Users.getUsers()

        # These methods would perform real DB queries in your model
        def surveyRequestsWhere(self, status): 
            if status == 50:
                return Surveys.get_customer_surveys_requests(status)
            elif status == 100:
                return Surveys.get_customer_activesurveys(status)
            elif status == 150:
                return Surveys.get_customer_activesurveys(status)
            else:
                return []
            
        def surveysWhere(self, status):
            if status == 100:
                return Surveys.get_customer_activesurveys(status)
            elif status == 150:
                return Surveys.get_customer_activesurveys(status)
            else:
                return []
    
    client = Client()
    
    active_requests = client.surveyRequestsWhere(50)
    active_surveys = client.surveysWhere(100)
    completed_surveys = client.surveyRequestsWhere(150)

    # Data for the reporting stats
    # TODO: Replace this with data that is generated from all credit card payments invoiced data
    # This allows us generate the data into a table without having to perform calculations on the fly
    reporting_stats = {
        'lifetime_value': 5250.75,
        'average_order': 210.03,
        'largest_order': 850.00,
        'smallest_order': 75.50,
        'first_order_date': "2025-08-26 12:34:56",
        'most_recent_order_date': "2025-08-26 12:34:56"
    }

    # Data for the nvd3.js chart
    chart_data = [{
        "key": "Monthly Spend",
        "values": [
            { "label" : "Jan" , "value" : 150.50 },
            { "label" : "Feb" , "value" : 200.00 },
            { "label" : "Mar" , "value" : 350.25 },
            { "label" : "Apr" , "value" : 275.00 }
        ]
    }]
    # --- END MOCK DATA ---

    context = {
        'client': client,
        'can_view_reports': True, # TODO: Replace with real permission check
        'reporting_stats': reporting_stats,
        'chart_data': chart_data,
        'active_requests': active_requests,
        'active_surveys': active_surveys,
        'completed_requests': completed_surveys,
    }

    return render_template('clients/detail.html', **context)

@client_bp.route('/<int:client_id>/edit', methods=['GET', 'POST'])
def edit_client(client_id):
    """Displays and handles the client edit form."""

    # --- MOCK DATA (Replace with a real database query to get the client by ID) ---
    class Client:
        def __init__(self, id,name,acc_number,account_billing,address_line_1,address_line_2,address_city,address_county,address_postcode):
            self.id = id
            self.name = name
            self.acc_number = acc_number
            self.account_billing = account_billing
            self.address_line_1 = address_line_1
            self.address_line_2 = address_line_2
            self.address_city = address_city
            self.address_county = address_county
            self.address_postcode = address_postcode
        
        def get_client_details():
            client_Sql = text("SELECT id, name, acc_number, account_billing, address_line_1, address_line_2, address_city, address_county, address_postcode FROM clients WHERE id = :client_id")
            
            return Client(**db.session.execute(client_Sql, { 'client_id': client_id}).mappings().first())
        
    client = Client.get_client_details()

    form = ClientEditForm()

    # If the form is submitted and is valid
    if form.validate_on_submit():
        sql = text("""
            UPDATE clients
            SET
                name = :name,
                acc_number = :acc_number,
                account_billing = :account_billing,
                address_line_1 = :address_line_1,
                address_line_2 = :address_line_2,
                address_city = :address_city,
                address_county = :address_county,
                address_postcode = :address_postcode
            WHERE id = :client_id
        """)

        # 2. Create a dictionary of parameters from the form data
        params = {
            'name': form.name.data,
            'acc_number': form.acc_number.data,
            'account_billing': form.account_billing.data,
            'address_line_1': form.address_line_1.data,
            'address_line_2': form.address_line_2.data,
            'address_city': form.address_city.data,
            'address_county': form.address_county.data,
            'address_postcode': form.address_postcode.data,
            'client_id': client_id
        }

        # 3. Execute the query and commit the transaction
        db.session.execute(sql, params)
        db.session.commit()
        
        flash(f'Client "{form.name.data}" updated successfully.', 'success')
        return redirect(url_for('client.show', client_id=client.id))

    if request.method == 'GET':
        form.name.data = client.name
        form.acc_number.data = client.acc_number
        form.account_billing.data = client.account_billing
        form.address_line_1.data = client.address_line_1
        form.address_line_2.data = client.address_line_2
        form.address_city.data = client.address_city
        form.address_county.data = client.address_county
        form.address_postcode.data = client.address_postcode

    return render_template('clients/edit.html', form=form, client=client)

@client_bp.route('/<int:client_id>/destroy', methods=['POST'])
def destroy(client_id):
    return f"Client {client_id} has been deleted."