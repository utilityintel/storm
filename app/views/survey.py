from flask import Blueprint, render_template, request, flash, Response, redirect, current_app, send_from_directory, url_for, current_app, session, jsonify
from ..utils.decorators import login_required
from sqlalchemy import text
from .. import db 
from datetime import datetime, timedelta
from shapely import wkt, Polygon
from ..forms import SurveyRequestEditForm
import base64
import json 
import pdfkit
import os
import xml.etree.ElementTree as ET
from defusedxml.ElementTree import parse as parse_xml_safely
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail, Attachment, FileContent, FileName
from PyPDF2 import PdfMerger
import io
from playwright.async_api import async_playwright 
import asyncio
import sys
import subprocess

# 1. Create a new blueprint for surveys
survey_bp = Blueprint(
    'survey', 
    __name__, 
    url_prefix='/surveys' # All routes in this file will be prefixed with /surveys
)


survey_bp = Blueprint('survey', __name__, url_prefix='/surveys')

@survey_bp.before_request
@login_required
def before_request():
    """Protects all the survey routes."""
    pass

@survey_bp.route('/')
def index():
    """
    This is the "New Requests" page. It fetches all survey requests
    with an 'active' status (which we assume is 50 although orginal codes states it's zero).
    """
    # Using raw SQL to get active survey requests
    sql = text("SELECT id, site_name, company, created_at, first_name, last_name FROM survey_requests WHERE status = :status_code AND NOT DELETED ORDER BY created_at DESC")
    
    try:
        results = db.session.execute(sql, {'status_code': 50}).mappings().all()
        active_requests = list(results)
    except Exception as e:
        flash(f"Database query for active requests failed: {e}", "danger")
        active_requests = []
    
    # Check if the app is in production mode. Flask's 'debug' mode is a good proxy for this.
    # In production (debug=False), use the live URL. Otherwise, use the dev URL.
    is_production = not current_app.debug

    return render_template(
        'surveys/request_list.html', 
        items=active_requests, 
        is_production=is_production
    )

# Add a placeholder for the "View Rejected" page link
@survey_bp.route('/requests/rejected')
def rejected_requests():
    class RejectedRequests:
        def __init__(self, id, created_at, site_name, company, first_name, last_name, email, primary_contact, additional_info, amount, status, area):
            try:
                self.id = id
                self.created_at = created_at
                self.site_name = site_name
                self.company = company
                self.first_name = first_name
                self.last_name = last_name
                self.email = email
                self.primary_contact = primary_contact
                self.additional_info = additional_info
                self.amount = amount
                self.status = status
                self.area = area
            except: 
                pass
        
        def getrejectedrequests():
            rejected_sql = text("""SELECT s.id,
                            s.created_at,
                            s.site_name,
                            s.company,
                            s.first_name,
                            s.last_name,
                            s.email,
                            s.primary_contact,
                            s.additional_info,
                            s.amount,
                            s.status,
                            ST_AsText(s.area) as area
                        FROM survey_requests s
                        LEFT JOIN products p
                            ON p.ID = s.product_id
                        LEFT JOIN plans pl
                            ON pl.ID = s.plan_id
                        WHERE Deleted""")
            
            rejected = db.session.execute(rejected_sql).mappings().all() 
            
            return [RejectedRequests(**row) for row in rejected]
    
    rejected_reuests = RejectedRequests.getrejectedrequests()
    
    return render_template('surveys/rejected.html', proposals=rejected_reuests)


@survey_bp.route('/requests') 
def new_requests():
    """This is the 'New Requests' page (previously index)."""
    # ... (code from the previous step for new requests) ...
    sql = text("SELECT id, site_name, company, created_at, first_name, last_name FROM survey_requests WHERE status = :status_code AND NOT DELETED ORDER BY created_at DESC")
    try:
        results = db.session.execute(sql, {'status_code': 50}).mappings().all()
        active_requests = list(results)
    except Exception as e:
        flash(f"Database query for active requests failed: {e}", "danger")
        active_requests = []
    is_production = not current_app.debug
    return render_template('surveys/request_list.html', items=active_requests, is_production=is_production)

@survey_bp.route('/completed') 
def completed_requests():
    sql = text("SELECT id, site_name, company, created_at, first_name, last_name, completed_date FROM surveys WHERE completed_date > date_sub(now(), INTERVAL 30 day) AND status = :status_code AND NOT DELETED ORDER BY created_at DESC")
    try:
        results = db.session.execute(sql, {'status_code': 150}).mappings().all()
        active_requests = list(results)
        return render_template('surveys/completed_request_list.html', reports=active_requests)
    except Exception as e:
        flash(f"Database query for active requests failed: {e}", "danger")
        active_requests = []
        is_production = not current_app.debug


# NEW function for this page
@survey_bp.route('/active')
def active_searches():
    """
    This is the "Active Searches" page. It fetches data for a multi-tab view.
    """
    user_id = session.get('user_id')

    #product_tabs_config = [
    #    {'id': 'prime', 'title': 'Prime', 'product_id': 1},
    #    {'id': 'premier', 'title': 'Premier', 'product_id': 3},
    #    {'id': 'cdm', 'title': 'CDM', 'product_id': 10},
    #    {'id': 'si', 'title': 'USIR', 'product_id': 8},
    #    {'id': 'consultancy', 'title': 'Consult', 'product_id': 11},
    #    {'id': 'ua', 'title': 'UA', 'product_id': 14},
    #    {'id': 'lsbud', 'title': 'LSBUD Es', 'product_id': 18},
    #    {'id': 'lsbud-comp', 'title': 'LSBUD Co', 'product_id': 19},
    #]

    product_tabs_config = [
        {'id': 'prime', 'title': 'Prime', 'product_id': 1 },
        {'id': 'premier', 'title': 'Premier', 'product_id': 3 },
        {'id': 'premierplus', 'title': 'Premier Plus', 'product_id': 4 },
        {'id': 'usir', 'title': 'USIR', 'product_id': 8 },
        {'id': 'cmd-1', 'title': 'CDM', 'product_id': 10 },
        {'id': 'consult', 'title': 'Consult', 'product_id': 11 },
        {'id': 'utilityassessment', 'title': 'Utility Assessment', 'product_id': 14 },
        {'id': 'lsbude', 'title': 'LSBUD Essentials', 'product_id': 18 },
        {'id': 'lsbudc', 'title': 'LSBUD Comprehensive', 'product_id': 19 }
    ]

    tabs_data = []

    # --- 1. Fetch data for "My Searches" tab ---
    try:
        sql_my_searches = text("SELECT * FROM surveys WHERE status = 100 AND assignee = :user_id AND NOT DELETED ORDER BY due_date ASC")
        my_searches_items = db.session.execute(sql_my_searches, {'user_id': user_id}).mappings().all()
        tabs_data.append({
            'id': 'my-searches',
            'title': 'My Searches',
            'count': len(my_searches_items),
            'reports': my_searches_items,
        })
    except Exception as e:
        flash(f"Database query for 'My Searches' failed: {e}", "danger")

    # --- 2. Fetch data for all other product tabs ---
    for config in product_tabs_config:
        try:
            sql_items = text("SELECT * FROM surveys WHERE status = 100 AND product_id = :product_id AND NOT DELETED ORDER BY due_date ASC")
            items = db.session.execute(sql_items, {'product_id': config['product_id']}).mappings().all()
            tabs_data.append({
                'id': config['id'],
                'title': config['title'],
                'count': len(items),
                'reports': items
            })
        except Exception as e:
            flash(f"Database query for product tab '{config['title']}' failed: {e}", "danger")

    return render_template('surveys/active_searches.html', tabs_list=tabs_data)


# --- 1. THE LIST VIEW ---
@survey_bp.route('/fee-proposals')
def fee_proposals_index():
    """
    This is the LIST page. It fetches all survey requests that are
    pending a fee proposal (status 25) and lists them.
    """
    # Using raw SQL to fetch the list of fee proposals
    sql = text("SELECT id, site_name, company, created_at FROM survey_requests WHERE status = :status_code AND NOT DELETED ORDER BY created_at DESC")
    
    try:
        results = db.session.execute(sql, {'status_code': 25}).mappings().all()
        proposals = list(results)
    except Exception as e:
        flash(f"Database query for proposal list failed: {e}", "danger")
        proposals = []
        
    return render_template('surveys/fee_proposal_list.html', proposals=proposals)


# --- 2. THE DETAIL VIEW ---
@survey_bp.route('/fee-proposals/<int:proposal_id>')
def fee_proposal_detail(proposal_id):
    """
    This is the DETAIL page. It shows the full printable proposal
    for a single survey request ID.
    """
    class Service:
        def __init__(self, name, plan_name):
            self.name = name
            self.plan_name = plan_name
            
    class SurveyRequest:
        def __init__(self, id, client_id, created_at, site_name, company, first_name, last_name, email, primary_contact, additional_info, product, plan, amount, status, area):
            try:
                self.id = id
                self.client_id = client_id
                self.created_at = created_at
                self.site_name = site_name
                self.company = company
                self.first_name = first_name
                self.last_name = last_name
                self.email = email
                self.primary_contact = primary_contact
                self.additional_info = additional_info
                self.services = Service(plan, product)
                self.amount = amount
                self.status = status
                self.area = area
            except:
                pass
            
        def get_proposal_details():
            fee_proposal_detail = text("""SELECT s.id,
                                            s.client as client_id,
                                            s.created_at,
                                            s.site_name,
                                            s.company,
                                            s.first_name,
                                            s.last_name,
                                            s.email,
                                            s.primary_contact,
                                            s.additional_info,
                                            p.Name as product,
                                            pl.name as plan,
                                            s.amount,
                                            s.status,
                                            ST_AsText(s.area) as area
                                        FROM survey_requests s
                                        LEFT JOIN products p
                                            ON p.ID = s.product_id
                                        LEFT JOIN plans pl
                                            ON pl.ID = s.plan_id
                                        WHERE s.id = :fp_id""")
            
            return SurveyRequest(**db.session.execute(fee_proposal_detail, { 'fp_id': proposal_id}).mappings().first())
        
        def geodetics(self):
            return {'area': {'surface': {'Hectares': 2.5}}}

        def quote_breakdown(self, providers, plancost, services, disbursment, options, estimate): 
            return {
                'providers': providers,
                'planCost': plancost,
                'services_breakdown': {'1': 50.00}, 
                'disbursements': disbursment,
                'options': options,
                'estimate': estimate 
            }
        
    disbursment_check_sql = text("""WITH poly as (
                                            SELECT area from survey_requests
                                             WHERE id = :survey_id
                                        )
                                        SELECT s.id, s.name as supplier_name, st.Name as type, sum(s.dispersement_cost) as quote FROM suppliers s
                                            INNER JOIN supplier_types st
                                                ON st.ID = s.supplier_type_id
                                        INNER JOIN supplier_zones sz
                                            on sz.Supplier_ID = s.id
                                        INNER JOIN poly p
                                            ON ST_Intersects(p.Area,sz.area)
                                        GROUP BY s.id;""")
    
    disbursments = []
    
    disbursments_list = db.session.execute(disbursment_check_sql, {'survey_id': proposal_id}).mappings().all()
    
    for disbursment in disbursments_list:
        disbursments.append({
            'supplier_id': disbursment['id'],
            'type': disbursment['type'],
                'data': { 'name': disbursment['supplier_name'], 'quote': disbursment['quote']}, 
        })    
    
    survey_request = SurveyRequest.get_proposal_details()

    wkt_polygon = survey_request.area.replace('POLYGON((', '')[:-2]
    coordinates = [[float(coord[1]), float(coord[0])] for coord in [point.split() for point in wkt_polygon.split(",")]]

    poly = Polygon(coordinates)
    centroid = poly.centroid
    ng_coords = [centroid.x, centroid.y]
    area_in_hectares = wkt.loads(survey_request.area).area / 1000
    
    #ng_coords = [1234,5678]
    
    created_date_formatted = survey_request.created_at.strftime('%Y-%m-%d %H:%M:%S')
    expiry_date_formatted = (survey_request.created_at + timedelta(days=90)).strftime('%Y-%m-%d %H:%M:%S')
    
    # Convert newlines to <br> tags for HTML display
    additional_info_html = survey_request.additional_info.replace('\n', '<br>')

        
    context = {
        'survey_request': survey_request,
        #'quote': survey_request.quote_breakdown(),
        'polygon_data': coordinates,
        'created_date_formatted': created_date_formatted,
        'expiry_date_formatted': expiry_date_formatted,
        'additional_info_html': additional_info_html,
        'is_oversize': survey_request.geodetics()['area']['surface']['Hectares'] > 3,
        'area_in_hectares': str(area_in_hectares)[0:3],
        'download_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'ng_coords': ng_coords,
        'providers': disbursments
    }

    return render_template('surveys/fee_proposal_detail.html', **context)

@survey_bp.route('/requests/<int:request_id>')
def show_request(request_id):
    """Shows the full details for a single survey request."""

    sql = text("""SELECT
               s.id, s.client as client_id, s.status, s.site_name, s.created_at, s.updated_at, s.source, s.reason, s.client, s.amount, s.client_ref,
               s.first_name, s.last_name, s.email, s.primary_contact, s.company, s.account_number, ST_AsText(s.area) as area,
               p.name as product_name, pl.name as plan_name, s.status, s.deleted
               FROM survey_requests s
                LEFT JOIN products p
                    on p.ID = s.product_id
                LEFT JOIN plans pl
                ON  pl.ID = s.plan_id
               WHERE s.id = :id
               ORDER BY created_at DESC""")
    try:
        results = db.session.execute(sql, {'id': request_id}).mappings().first()
        survey_request = results
    except Exception as e:
        flash(f"Database query for active requests failed: {e}", "danger")
        survey_request = []

    disbursment_check_sql = text("""WITH poly as (
                                            SELECT area from survey_requests
                                             WHERE id = :survey_id
                                        )
                                        SELECT s.id, s.name as supplier_name, st.Name as type, sum(s.dispersement_cost) as quote FROM suppliers s
                                            INNER JOIN supplier_types st
                                                ON st.ID = s.supplier_type_id
                                        INNER JOIN supplier_zones sz
                                            on sz.Supplier_ID = s.id
                                        INNER JOIN poly p
                                            ON ST_Intersects(p.Area,sz.area)
                                        WHERE NOT s.optional
                                        GROUP BY s.id;""")
    
    optional_check_sql = text("""SELECT sup.id, sup.name as supplier_name, st.Name as type, sum(sup.dispersement_cost) as quote FROM survey_requests sr
                                    INNER JOIN survey_request_options sro
                                        ON sr.id = sro.Survey_Request_ID
                                    INNER JOIN suppliers sup
                                        ON sup.id = sro.Supplier_ID
                                    INNER JOIN supplier_types st
                                        ON st.ID = sup.supplier_type_id
                                    WHERE sr.id = :s_id;""")
    
    disbursments = []
    
    disbursments_list = db.session.execute(disbursment_check_sql, {'survey_id': request_id}).mappings().all()
    
    for disbursment in disbursments_list:
        disbursments.append({
            'supplier_id': disbursment['id'],
            'type': disbursment['type'],
                'data': { 'name': disbursment['supplier_name'], 'quote': disbursment['quote'], 'optional': False }, 
        })    
        
    optional_disbursments = []
    optional_disbursments_list = db.session.execute(optional_check_sql, {'s_id': request_id}).mappings().all()
    
    for disbursment in optional_disbursments_list:
        if disbursment['id'] is None:
            continue
        optional_disbursments.append({
            'supplier_id': disbursment['id'],
            'type': disbursment['type'],
                'data': { 'name': disbursment['supplier_name'], 'quote': disbursment['quote'], 'optional': True }
        })    
    
    wkt_polygon = survey_request['area'].replace('POLYGON((', '')[:-2]
    coordinates = [[float(coord[1]), float(coord[0])] for coord in [point.split() for point in wkt_polygon.split(",")]]

    poly = Polygon(coordinates)
    centroid = poly.centroid
    ng_coords = [centroid.x, centroid.y]
    area_in_hectares = wkt.loads(survey_request.area).area / 1000
    
    context = {
        'survey_request': survey_request,
        'area_in_hectares': str(area_in_hectares)[0:3],
        'ng_coords': ng_coords,
        'providers': disbursments,
        'optional_providers_included': len(optional_disbursments) > 0,
        'optional_providers': optional_disbursments,
        'polygon_data': coordinates
    }

    return render_template('surveys/request_detail.html', **context)

@survey_bp.route('/<int:survey_id>')
def show_survey(survey_id):
    """Shows the full details for a single active or completed survey."""
    
    class User:
        user = session.get('user_id')
        first_name = session.get('first_name')
        last_name = session.get('last_name')
        email = session.get('email')

    class MockDocument:
        version = "1.0"
        size = 1234567
        document_filename = "Mock_Final_Report.pdf"
        marked_as = datetime.utcnow() - timedelta(days=1)
        user = User()

    class Survey:
        def __init__(self, id, client_id, status, company, first_name, last_name, email, primary_contact, additional_info, site_name, area, reason, source, exclude_water, address, poll_token, report_type, product_selected, reference ,created_at ,due_date ,request, deleted, assignee):
            self.id = id
            self.client_id = client_id
            self.status = status
            self.company = company
            self.first_name = first_name
            self.last_name = last_name
            self.email = email
            self.primary_contact = primary_contact
            self.additional_info = additional_info
            self.site_name = site_name
            self.area = area
            self.reason = reason
            self.source = source
            self.exclude_water = "Yes" if exclude_water == 0 else "No"
            self.address = address
            self.poll_token = poll_token
            self.report_type = report_type
            self.product_selected = product_selected
            self.reference = reference
            self.created_at = created_at
            self.due_date = due_date
            self.request = request
            self.issued_documents = [MockDocument()]
            self.attachments = []
            self.payments = []
            self.providers = {} # This would be a complex structure of provider data
            self.boundary_color_id = 0 # Default boundary color ID
            self.deleted = deleted
            self.percent = 0
            self.assignee = assignee
            
        def get_survey_request(request_id):
            sql = text("""SELECT s.id, s.client_id, s.status, s.company, s.first_name, s.last_name, s.email, s.primary_contact, s.additional_info,
                                   s.site_name, ST_AsText(s.area) as area, s.reason, sr.source, s.exclude_water, "ADDRESS" as address,
                                   ifnull(sr.poll_token, '-') as poll_token, pl.Name as report_type, p.Name as product_selected,
                                   s.reference, s.created_at, s.due_date, sr.id as request, s.deleted,
                                   concat(u.first_name, ' ', u.last_name) as assignee

                             FROM surveys s
                             INNER JOIN survey_requests sr
                                 ON sr.id = s.survey_request_id
                             LEFT JOIN users u
                                 ON u.id = s.assignee
                             LEFT JOIN products p
                                 ON p.ID = s.product_id
                             LEFT JOIN plans pl
                                 ON  pl.ID = s.plan_id
                            WHERE s.id = :id
                            ORDER BY created_at DESC""")
            try:
                return Survey(**db.session.execute(sql, {'id': request_id}).mappings().all()[0])
        
            except Exception as e:
                return[]
       
    survey = Survey.get_survey_request(survey_id)

    disbursment_check_sql = text("""WITH poly as (
                                            SELECT area from surveys
                                             WHERE id = :survey_id
                                        )
                                        SELECT s.id, s.name as supplier_name, st.Name as type, sum(s.dispersement_cost) as quote FROM suppliers s
                                            INNER JOIN supplier_types st
                                                ON st.ID = s.supplier_type_id
                                        INNER JOIN supplier_zones sz
                                            on sz.Supplier_ID = s.id
                                        INNER JOIN poly p
                                            ON ST_Intersects(p.Area,sz.area)
                                        WHERE NOT s.optional
                                        GROUP BY s.id;""")
    
    optional_check_sql = text("""SELECT sup.id, sup.name as supplier_name, st.Name as type, sum(sup.dispersement_cost) as quote FROM surveys sr
                                    INNER JOIN survey_request_options sro
                                        ON sr.id = sro.Survey_Request_ID
                                    INNER JOIN suppliers sup
                                        ON sup.id = sro.Supplier_ID
                                    INNER JOIN supplier_types st
                                        ON st.ID = sup.supplier_type_id
                                    WHERE sr.id = :s_id;""")
    
    disbursments = []
    
    disbursments_list = db.session.execute(disbursment_check_sql, {'survey_id': survey_id}).mappings().all()
    
    for disbursment in disbursments_list:
        disbursments.append({
            'supplier_id': disbursment['id'],
            'type': disbursment['type'],
                'data': { 'name': disbursment['supplier_name'], 'quote': disbursment['quote'], 'optional': False }, 
        })    
        
    optional_disbursments = []
    optional_disbursments_list = db.session.execute(optional_check_sql, {'s_id': survey_id}).mappings().all()
    
    for disbursment in optional_disbursments_list:
        if disbursment['id'] is None:
            continue
        optional_disbursments.append({
            'supplier_id': disbursment['id'],
            'type': disbursment['type'],
                'data': { 'name': disbursment['supplier_name'], 'quote': disbursment['quote'], 'optional': True }
        })    
    
        
    responses_sql = text("""SELECT st.name as r_type, sr.supplier_id, sr.name as supplier_name, sr.status, 
                                       IF(sa.filename IS NULL, NULL, JSON_ARRAYAGG(
                                            JSON_OBJECT(
                                                'id', sa.ID,
                                                'name', sa.Filename,
                                                'size', sa.Size,
                                                'type', sa.Type
                                            )
                                        )) AS files
                            FROM survey_responses sr
                            INNER JOIN supplier_types st
                                ON st.ID = sr.supplier_type_id
                            LEFT JOIN survey_response_attachments sa
                                ON sa.Survey_response_id = sr.survey_id
                                AND sa.supplier_id = sr.supplier_id
                                AND NOT sa.deleted
                                WHERE sr.survey_id = :id
                                
                            GROUP BY sr.supplier_id;""")
    
    results = db.session.execute(responses_sql, {'id': survey_id}).mappings().all()

    provider_responses = {}
    for response in results:
        r_type = response['r_type']
        supplier_data = {
            'id': response['supplier_id'],
            'name': response['supplier_name'],
            'status': response['status'],
            'attachments': json.loads(response['files']) if response['files'] else []
        }
        if r_type not in provider_responses:
            provider_responses[r_type] = []
        provider_responses[r_type].append(supplier_data)
     
    processed_providers = {}
    
    completed_responses = 0
    total_responses = 0
    for provider_type, suppliers in provider_responses.items():
        processed_suppliers = []
        for supplier in suppliers:
            total_responses += 1
            actions = []
            status_info = {'label': 'Unknown', 'colour': 'secondary'}

            if supplier['status'] == 0: # Pending
                status_info = {'label': 'Pending', 'colour': 'bg-secondary'}
                actions.append({'name': 'Contacted', 'transition': 100, 'class': 'btn-primary'})
                actions.append({'name': 'Desk Research', 'transition': 200, 'class': 'btn-info'})
            elif supplier['status'] > 0 and supplier['status'] <= 100: # Contacted
                status_info = {'label': 'Contacted', 'colour': 'bg-primary'}
                actions.append({'name': 'Not Affected', 'transition': 375, 'class': 'btn-success'})
                actions.append({'name': 'Vicinity', 'transition': 350, 'class': 'btn-warning'})
                actions.append({'name': 'Affected', 'transition': 325, 'class': 'btn-danger'})
                completed_responses += 0
            elif supplier['status'] > 100 and supplier['status'] <= 200: # Desk Research
                status_info = {'label': 'Desk Research', 'colour': 'bg-info'}
                actions.append({'name': 'Not Affected', 'transition': 275, 'class': 'btn-success'})
                actions.append({'name': 'Vicinity', 'transition': 250, 'class': 'btn-warning'})
                actions.append({'name': 'Affected', 'transition': 225, 'class': 'btn-danger'})
                completed_responses += 1
            elif supplier['status'] >= 325 and supplier['status'] <= 375:
                status_info = get_status_type(supplier['status'])
                actions.append({'name': 'Not Affected', 'transition': 375, 'class': 'btn-success'})
                actions.append({'name': 'Vicinity', 'transition': 350, 'class': 'btn-warning'})
                actions.append({'name': 'Affected', 'transition': 325, 'class': 'btn-danger'})
                completed_responses += 1
            elif supplier['status'] >= 225 and supplier['status'] <= 275:
                status_info = get_status_type(supplier['status'])
                actions.append({'name': 'Not Affected', 'transition': 275, 'class': 'btn-success'})
                actions.append({'name': 'Vicinity', 'transition': 250, 'class': 'btn-warning'})
                actions.append({'name': 'Affected', 'transition': 225, 'class': 'btn-danger'})
                completed_responses += 1
            
            # Add the processed data to the supplier dictionary
            supplier['available_actions'] = actions
            supplier['status_info'] = status_info
            processed_suppliers.append(supplier)
        processed_providers[provider_type] = processed_suppliers

    survey.percent = round((completed_responses / total_responses) * 100, 2)
    
    due_date_humanized = survey.due_date
    
    wkt_polygon = survey.area.replace('POLYGON((', '')[:-2]
    coordinates = [[float(coord[1]), float(coord[0])] for coord in [point.split() for point in wkt_polygon.split(",")]]

    poly = Polygon(coordinates)
    centroid = poly.centroid
    ng_coords = [centroid.x, centroid.y]
    area_in_hectares = wkt.loads(survey.area).area / 1000

    context = {
        'survey': survey,
        'due_date_humanized': due_date_humanized,
        'polygon_data': coordinates,
        'hectacres': str(area_in_hectares)[0:3],
        'ng_coords': ng_coords,
        'can_manage_assignments': True, 
        'providers': disbursments,
        'optional_providers_included': len(optional_disbursments) > 0,
        'optional_providers': optional_disbursments,
        'supplier_response': processed_providers
    }

    return render_template('surveys/active_search_details.html', **context)

def get_status_type(status):
   match str(status)[1:3]:
       case _ if str(status)[1:3] == "75":
           return {'label': 'Not Affected',  'colour': 'bg-success'}
       case _ if str(status)[1:3] == "50":
           return {'label': 'Vicinity', 'colour': 'bg-warning'}
       case _ if str(status)[1:3] == "25":
            return {'label': 'Affected', 'colour': 'bg-danger'}

@survey_bp.route('/update_response/<int:supplier_id>/<int:survey_id>', methods=['POST'])
def update_status(supplier_id, survey_id):
    try:
        new_status = request.form.get('status')
        update_sql = text("UPDATE survey_responses SET `status` = :stat_id WHERE supplier_id = :supplier_id AND survey_id = :sur_id;")
        
        db.session.execute(update_sql, { 'stat_id': new_status, 'supplier_id': supplier_id, 'sur_id': survey_id })
        db.session.commit()
        
        flash(f"Updated Response for supplier {supplier_id}", "success")
        return jsonify({
            'success': True
        })
    except Exception as e:
        flash("something went wrong", "Danger")
        return jsonify({
            'success': True
        })

@survey_bp.route('/get_suppliers', methods=['GET'])
def get_suppliers():
    """Returns a list of all suppliers for the dropdown."""
    suppliers = []
    supplier_sql = text("SELECT id, name FROM suppliers")
    
    for sup in db.session.execute(supplier_sql).mappings().all():
        supplier = {
            'id': sup.id,
            'name': sup.name
        }
        suppliers.append(supplier)
    return jsonify(suppliers)

@survey_bp.route('/add_supplier-response/<int:report_id>', methods=['POST'])
def add_supplier_response(report_id):
    try:
        supplier_id = request.form.get('supplier_id', type=int)
        delete_sql = text("""INSERT INTO survey_responses (survey_id, supplier_id, supplier_type_id, name, enquiry_cost, dispersement_cost, status, created_at, updated_at)
                            SELECT :reportid, s.id, s.supplier_type_id, s.name, s.enquiry_cost, s.dispersement_cost, 0, NOW(), NOW()  FROM suppliers s
                            WHERE s.id = :sup_id;""")
        db.session.execute(delete_sql, { 'reportid': report_id, 'sup_id': supplier_id })
        db.session.commit()
        flash("Supplier Added", "success")
        return jsonify({'success': True})
    except Exception as e:
        flash(f"something went wrong { e }", "danger")
        return jsonify({'success': False})

@survey_bp.route('/remove_supplier/<int:report_id>/<int:supplier_id>', methods=['POST'])
def remove_supplier(report_id, supplier_id):
    try:
        delete_sql = text("DELETE FROM survey_responses WHERE survey_id = :reportid AND supplier_id = :sup_id")
        db.session.execute(delete_sql, { 'reportid': report_id, 'sup_id': supplier_id })
        db.session.commit()
        flash("Supplier Removed", "success")
        return jsonify({'success': True})
    except Exception as e:
        flash(f"something went wrong { e }", "danger")
        return jsonify({'success': False})
    
@survey_bp.route('/delete_document/<int:report_id>', methods=['POST'])
def delete_attachment(report_id):
    try:
        delete_sql = text("UPDATE survey_attachments SET deleted = NOT deleted WHERE id = :reportid")
        db.session.execute(delete_sql, { 'reportid': report_id })
        db.session.commit()
        flash(f"Document has been removed {report_id}", "success")
        return jsonify({'success': True})
    except Exception as e:
        flash(f"something went wrong { e }", "danger")
        return jsonify({'success': False})

@survey_bp.route('/download_document/<int:report_id>', methods=['GET'])
def download_attachment(report_id):
    try:
        
        flash(f"Downloading attachment {report_id}", "success")

        file_sql = text("SELECT file_path, filename, normalised_filename FROM survey_response_attachments WHERE id = :report_id")
        file_path = db.session.execute(file_sql, {'report_id': report_id}).mappings().first()

        directory = os.path.join(
            os.path.dirname(current_app.root_path),
            'uploads',
            'survey_files', 
            file_path['file_path']
        )
        return send_from_directory(directory, file_path['normalised_filename'],  as_attachment=True, download_name=file_path['filename'])
    
    except Exception as e:
        flash(f"Something went wrong {e}", "danger")
        return jsonify({'success': False})


@survey_bp.route('/activerequests/<int:request_id>')
def show_active_request(request_id):
    """Shows the full details for a single survey request."""

    sql = text("""SELECT
                    s.id, s.status, s.site_name, s.created_at, s.updated_at, sr.source, s.reason, s.client, sr.amount, s.reference,
                    s.first_name, s.last_name, s.email, s.primary_contact, s.company, s.account_number, ST_AsText(s.area) as area,
                    p.name as product_name, pl.name as plan_name, s.status, s.deleted
                FROM surveys s
                INNER JOIN survey_requests sr
                    ON sr.id = s.survey_request_id
                LEFT JOIN products p
                    ON p.ID = s.product_id
                LEFT JOIN plans pl
                    ON  pl.ID = s.plan_id
               WHERE s.id = :id
               ORDER BY created_at DESC""")
    try:
        results = db.session.execute(sql, {'id': request_id}).mappings().all()
        survey_request = results[0]
    except Exception as e:
        flash(f"Database query for active requests failed: {e}", "danger")
        survey_request = []

    disbursment_check_sql = text("""WITH poly as (
                                            SELECT area from survey_requests
                                             WHERE id = :survey_id
                                        )
                                        SELECT s.id, s.name as supplier_name, st.Name as type, sum(s.dispersement_cost) as quote FROM suppliers s
                                            INNER JOIN supplier_types st
                                                ON st.ID = s.supplier_type_id
                                        INNER JOIN supplier_zones sz
                                            on sz.Supplier_ID = s.id
                                        INNER JOIN poly p
                                            ON ST_Intersects(p.Area,sz.area)
                                        WHERE NOT s.optional
                                        GROUP BY s.id;""")
    
    optional_check_sql = text("""SELECT sup.id, sup.name as supplier_name, st.Name as type, sum(sup.dispersement_cost) as quote 
                              FROM survey_requests sr
                                    INNER JOIN survey_request_options sro
                                        ON sr.id = sro.Survey_Request_ID
                                    INNER JOIN suppliers sup
                                        ON sup.id = sro.Supplier_ID
                                    INNER JOIN supplier_types st
                                        ON st.ID = sup.supplier_type_id
                                    WHERE sr.id = :s_id;""")
    
    disbursments = []
    
    disbursments_list = db.session.execute(disbursment_check_sql, {'survey_id': request_id}).mappings().all()
    
    for disbursment in disbursments_list:
        disbursments.append({
            'supplier_id': disbursment['id'],
            'type': disbursment['type'],
                'data': { 'name': disbursment['supplier_name'], 'quote': disbursment['quote'], 'optional': False }, 
        })    
        
    optional_disbursments = []
    optional_disbursments_list = db.session.execute(optional_check_sql, {'s_id': request_id}).mappings().all()
    
    for disbursment in optional_disbursments_list:
        if disbursment['id'] is None:
            continue
        optional_disbursments.append({
            'supplier_id': disbursment['id'],
            'type': disbursment['type'],
                'data': { 'name': disbursment['supplier_name'], 'quote': disbursment['quote'], 'optional': True }
        })    
    
    
    wkt_polygon = survey_request['area'].replace('POLYGON((', '')[:-2]
    coordinates = [[float(coord[1]), float(coord[0])] for coord in [point.split() for point in wkt_polygon.split(",")]]

    poly = Polygon(coordinates)
    centroid = poly.centroid
    ng_coords = [centroid.x, centroid.y]
    
    area_in_hectares = wkt.loads(survey_request['area']).area / 1000
    context = {
        'survey_request': survey_request,
        'area_in_hectares': str(area_in_hectares)[0:3],
        'ng_coords': ng_coords,
        'providers': disbursments,
        'optional_providers_included': len(optional_disbursments) > 0,
        'optional_providers': optional_disbursments,
        'polygon_data': coordinates
    }

    return render_template('surveys/request_detail.html', **context)

# --- Add placeholder routes for the buttons on the detail page ---

@survey_bp.route('/quote/accept_quote/<int:request_id>')
def accept_quote(request_id):
    sql = text("UPDATE survey_requests SET status = 50 WHERE id = :id")

    try:
        result = db.session.execute(sql, {'id': request_id})
        db.session.commit()
        
        if result.rowcount == 0:
            return f"Request {request_id} not found."
                
        return show_request(request_id)
    
    except Exception as e:
        db.session.rollback()
        flash(f"something went wrong promoting the request: {e}, this has been rolled back", "danger")

@survey_bp.route('complete/<int:survey_id>/<int:status>')
def complete_survey(survey_id, status):
    try:
        userid = session.get('user_id')
        if status == 150:
            update_sql = text("UPDATE surveys SET status = :newstatus, updated_at = now(), completed_date = NOW(), completed_by_user = :userid WHERE id = :id")  
        elif status == 100:
            update_sql = text("UPDATE surveys SET status = :newstatus, updated_at = now(), completed_date =null, completed_by_user = null WHERE id = :id")  
        
        db.session.execute(update_sql, { 'newstatus': status, 'userid': userid, 'id': survey_id})
        db.session.commit()  
        transition = "active" if status == 100 else "complete"
        flash(f"Survey has been marked as {transition}", "success")
        
        if status == 150:
            return completed_requests()
        else:
            return active_searches()
    except Exception as e:
        flash(f"Something went wrong marking this survey as complete, {e}", "danger")
        return show_survey(survey_id)
        
@survey_bp.route('/requests/accept/<int:request_id>/<int:client_id>')
def accept_request(request_id, client_id):
    user_id = session.get('user_id')
    sql = text("UPDATE survey_requests SET status = 100, assignee = :userid WHERE id = :id")
    
    moveToSurveysql = text("""
                    INSERT INTO surveys (client_id, survey_request_id, reference, company, first_name, last_name, email, account_number,
                 additional_info, area, primary_contact, status, boundary, created_at, updated_at, site_name,
                 reason, client, due_date, plan_id, exclude_water, address, assignee, product_id)
                 
                    SELECT client, sr.id, client_ref, company, first_name, last_name, email, account_number,
                                         additional_info, area, primary_contact, status, 1, sr.created_at, sr.updated_at, site_name,
                                         reason, client,
                                         if (SUBSTRING_INDEX(ps.Timescale, ' ', -1) = 'days',
                                            DATE_ADD(NOW(), INTERVAL replace(substring_index(ps.Timescale, ' ', 1), '+','') DAY),
                                            DATE_ADD(NOW(), INTERVAL replace(substring_index(ps.Timescale, ' ', 1), '+','') MINUTE )),
                                        sr.plan_id, exclude_water, "Address to be populated", assignee, product_id
                    FROM survey_requests sr
                    INNER JOIN plans ps
                        ON ps.ID = sr.plan_id
                    WHERE sr.id = :request_id;""")
    
    try:
        result = db.session.execute(sql, {'id': request_id, 'userid': user_id})
        db.session.commit()
        
        if result.rowcount == 0:
            flash (f"Request {request_id} not found.", "danger")
        
        move_result = db.session.execute(moveToSurveysql, {'request_id': request_id })
        db.session.commit()
        
        if move_result.lastrowid == 0:
            flash(f"Failed to create survey for request {request_id}.", "danger")
        
        #Add responses
        response_sql = text("""INSERT INTO survey_responses (survey_id, supplier_id, supplier_type_id, NAME, enquiry_cost,
                                                 dispersement_cost, `order`)
                                WITH poly as (
                                    SELECT s.id as survey_id, area
                                    FROM survey_requests s
                                     WHERE s.id = :survey_id
                                )
                                SELECT :new_survey_id, s.id, s.supplier_type_id, s.name, s.enquiry_cost, s.dispersement_cost, s.`order`
                                FROM suppliers s
                                INNER JOIN supplier_types st
                                    ON st.ID = s.supplier_type_id
                                INNER JOIN supplier_zones sz
                                    on sz.Supplier_ID = s.id
                                INNER JOIN poly p
                                    ON ST_Intersects(p.Area,sz.area)
                                WHERE NOT s.optional
                                GROUP BY s.id;""")
        
        db.session.execute(response_sql, { 'survey_id': request_id, 'new_survey_id': move_result.lastrowid})
        db.session.commit()

        optional_response_sql = text("""INSERT INTO survey_responses (survey_id, supplier_id, supplier_type_id, NAME, enquiry_cost,
                                                                                 dispersement_cost, `order`)
                                SELECT :new_survey_id, s.id, s.supplier_type_id, s.name, s.enquiry_cost, s.dispersement_cost, s.`order`
                                FROM survey_requests sur
                                LEFT JOIN survey_request_options sro
                                    ON sro.Survey_Request_ID = sur.id
                                INNER JOIN suppliers s
                                    ON s.id = sro.Supplier_ID
                                 WHERE sur.id = :survey_id
                                AND s.optional;""")
        
        db.session.execute(optional_response_sql, { 'survey_id': request_id, 'new_survey_id': move_result.lastrowid})
        db.session.commit()
        
        survey_data_sql = text("SELECT id, site_name, ST_Astext(area) as area from survey_requests WHERE id = :s_id")
        survey_data = db.session.execute(survey_data_sql, { 's_id': request_id }).mappings().first()
        
        
        #os.mkdirs(f"/var/www/storm.utilityintel.co.uk/html/uploads/survey_files/client_{client}/survey_{survey_id}", exists_ok=True)
        base_upload_folder = current_app.config['UPLOAD_FOLDER']
        relative_path = os.path.join(f"client_{client_id}", f"survey_{ move_result.lastrowid}")
        full_upload_path = os.path.join(base_upload_folder, relative_path)

        os.makedirs(full_upload_path, exist_ok=True)
        
        wkt_polygon = survey_data['area'].replace('POLYGON((', '')[:-2]
        coordinates = [[float(coord[0]), float(coord[1])] for coord in [point.split() for point in wkt_polygon.split(",")]]
        location = Polygon(coordinates).centroid
        
        for page in [True, False]:
            site_plan = generate_map_image(coordinates, survey_data['site_name'], move_result.lastrowid, client_id,  page)
        
        flash(f"Survey {request_id} has been accepted.")
        return index()
    
    except Exception as e:
        db.session.rollback()
        flash(f"something went wrong promoting the request: {e}", "danger")
    #return render_template('surveys/request_accepted.html', request_id=request_id)

@survey_bp.route('/requests/<int:request_id>/edit', methods=['GET', 'POST'])
def edit_request(request_id):
    """Displays and handles the survey request edit form."""

    class SurveyRequest:
        def __init__(self, request_id, first_name, last_name, primary_contact, email, account_number, company, product_id, plan_id, client, reason, site_name, additional_info, amount):
            self.id = request_id
            self.first_name = first_name
            self.last_name = last_name
            self.primary_contact = primary_contact
            self.email = email
            self.account_number = account_number
            self.company =  company
            self.product_id = product_id
            self.plan_id =  plan_id
            self.client = client
            self.reason = reason
            self.site_name =  site_name
            self.additional_info = additional_info
            self.amount = amount
            
        def getDetails(req_id):
            sql = text("""SELECT id as request_id, first_name, last_name,
                            primary_contact, email, account_number, company,
                            product_id, plan_id, client, reason, site_name, additional_info, amount
                        FROM survey_requests
                        WHERE id = :requestid""")
            
            details = db.session.execute(sql, { 'requestid': req_id }).mappings().all()
            return SurveyRequest(**details[0])

    survey_request = SurveyRequest.getDetails(request_id)
    product_list = [(3, 'Premier'), (1, 'Prime'), (4, 'Premier Plus'), (3, 'CDM')] #TODO: Fetched from DB
    plan_list = [(1,'20 Day Search'),(2,'10 Day Search'),(3,'5 Day Search'),(4,'24 Hour Search'),(6,'30 Day Search'),(7,'15 Day Enquiry')]

    form = SurveyRequestEditForm()

    # We must populate the choices for the dropdowns on every request
    form.product_id.choices = product_list
    form.plan_id.choices = plan_list

    if form.validate_on_submit():
        sql = text("""
            UPDATE survey_requests
            SET
                first_name = :first_name,
                last_name = :last_name,
                primary_contact = :primary_contact,
                email = :email,
                account_number = :account_number,
                company = :company,
                product_id = :product_id,
                plan_id = :plan_id,
                client = :client,
                reason = :reason,
                site_name = :site_name,
                additional_info = :additional_info,
                amount = :amount
            WHERE id = :request_id
        """)

        # 2. Create a dictionary of parameters from the form data
        params = {
            "first_name": form.first_name.data,
            "last_name": form.last_name.data,
            "primary_contact": form.primary_contact.data,
            "email": form.email.data,
            "account_number": form.account_number.data,
            "company": form.company.data,
            "product_id": form.product_id.data,
            "plan_id": form.plan_id.data,
            "client": form.client.data,
            "reason": form.reason.data,
            "site_name": form.site_name.data,
            "additional_info": form.additional_info.data,
            "amount": form.amount.data,
            "request_id": request_id
        }

        # 3. Execute the query and commit the transaction
        db.session.execute(sql, params)
        db.session.commit()
        
        flash(f'Request {survey_request.id} updated successfully.', 'success')
        return redirect(url_for('survey.show_request', request_id=survey_request.id))

    # For a GET request, populate the form with the object's current data
    if request.method == 'GET':
        form.first_name.data = survey_request.first_name
        form.last_name.data = survey_request.last_name
        form.primary_contact.data = survey_request.primary_contact
        form.email.data = survey_request.email
        form.account_number.data = survey_request.account_number
        form.company.data = survey_request.company
        form.product_id.data = survey_request.product_id
        form.plan_id.data = survey_request.plan_id
        form.client.data = survey_request.client
        form.reason.data = survey_request.reason
        form.site_name.data = survey_request.site_name
        form.additional_info.data = survey_request.additional_info
        form.amount.data = survey_request.amount

    return render_template('surveys/request_edit.html', form=form, survey_request=survey_request)

@survey_bp.route('/survey/<int:survey_id>/edit', methods=['GET', 'POST'])
def edit_survey(survey_id):
    """Displays and handles the survey request edit form."""

    class SurveyRequest:
        def __init__(self, request_id, first_name, last_name, primary_contact, email, account_number, company, product_id, plan_id, client, reason, site_name, additional_info):
            self.id = request_id
            self.first_name = first_name
            self.last_name = last_name
            self.primary_contact = primary_contact
            self.email = email
            self.account_number = account_number
            self.company =  company
            self.product_id = product_id
            self.plan_id =  plan_id
            self.client = client
            self.reason = reason
            self.site_name =  site_name
            self.additional_info = additional_info
            
        def getDetails(req_id):
            sql = text("""SELECT s.id as request_id, s.first_name, s.last_name,
                            s.primary_contact, s.email, s.account_number, s.company,
                            s.product_id, s.plan_id, s.client, s.reason, s.site_name, s.additional_info
                        FROM surveys s
                        WHERE s.id = :requestid""")
            
            details = db.session.execute(sql, { 'requestid': req_id }).mappings().all()
            return SurveyRequest(**details[0])

    survey = SurveyRequest.getDetails(survey_id)
    product_list = [(1, 'Premier'), (2, 'Prime'), (3, 'CDM')] # Fetched from DB
    plan_list = [(1, '10 Day'), (2, '20 Day')] # Fetched from DB


    form = SurveyRequestEditForm()

    # We must populate the choices for the dropdowns on every request
    form.product_id.choices = product_list
    form.plan_id.choices = plan_list

    if form.validate_on_submit():
        sql = text("""
            UPDATE surveys
            SET
                first_name = :first_name,
                last_name = :last_name,
                primary_contact = :primary_contact,
                email = :email,
                account_number = :account_number,
                company = :company,
                product_id = :product_id,
                plan_id = :plan_id,
                client = :client,
                reason = :reason,
                site_name = :site_name,
                additional_info = :additional_info
            WHERE id = :request_id
        """)

        # 2. Create a dictionary of parameters from the form data
        params = {
            "first_name": form.first_name.data,
            "last_name": form.last_name.data,
            "primary_contact": form.primary_contact.data,
            "email": form.email.data,
            "account_number": form.account_number.data,
            "company": form.company.data,
            "product_id": form.product_id.data,
            "plan_id": form.plan_id.data,
            "client": form.client.data,
            "reason": form.reason.data,
            "site_name": form.site_name.data,
            "additional_info": form.additional_info.data,
            "request_id": survey_id
        }

        # 3. Execute the query and commit the transaction
        db.session.execute(sql, params)
        db.session.commit()

        flash(f'Request {survey.id} updated successfully.', 'success')
        return redirect(url_for('survey.show_survey', survey_id=survey.id))

    # For a GET request, populate the form with the object's current data
    if request.method == 'GET':
        form.first_name.data = survey.first_name
        form.last_name.data = survey.last_name
        form.primary_contact.data = survey.primary_contact
        form.email.data = survey.email
        form.account_number.data = survey.account_number
        form.company.data = survey.company
        form.product_id.data = survey.product_id
        form.plan_id.data = survey.plan_id
        form.client.data = survey.client
        form.reason.data = survey.reason
        form.site_name.data = survey.site_name
        form.additional_info.data = survey.additional_info

    return render_template('surveys/survey_edit.html', form=form, survey=survey)

@survey_bp.route('/requests/<int:request_id>/destroy', methods=['POST'])
def destroy_request(request_id):
    # TODO: Add logic to reject/delete the request
    for table in ['survey_requests', 'surveys']:
        deleted_sql = text(f"UPDATE {table} SET deleted = NOT deleted wHERE id = :s_id")
        db.session.execute(deleted_sql, { 's_id': request_id})
        db.session.commit();
    
    flash("this request has been actioned", "success")
    return index()


# 2. Protect all routes in this blueprint
# This is a convenient way to apply the @login_required decorator to every
# single route defined in this file.
@survey_bp.before_request
@login_required
def before_request():
    """Protects all the survey routes."""
    pass

@survey_bp.route('getallusers')
def get_all_users():
    try:
        return jsonify({
            { 'id:': 1, 'name': "daniel richardson" },
            { 'id:': 2, 'name': "Rod Adkins" }
        })
    except Exception as e:
        flash(f"something went wrong getting the list of users", "danger")
        return jsonify({'success': False})
    
@survey_bp.route('assignuser/<int:survey_id>', methods=['POST'])
def assigne_user_to_survey(survey_id):
    try:
        user_id = session.get('user_id')
        name = ' '.join([session.get('first_name'), session.get('last_name')])
        assign_sql = text("UPDATE surveys SET assignee = :userid WHERE id = :id")
        
        db.session.execute(assign_sql, { 'userid': user_id, 'id': survey_id})
        db.session.commit();
        
        flash(f"{name} assigned to {survey_id}", 'success')
        return jsonify({'new_assignee_name': name, 'success': True})
    except Exception as e:    
        flash(f"something went wrong assigning the user e: {e}", "danger")
        return jsonify({'success': False})
    

@survey_bp.route('/surveys/<int:survey_id>/email', methods=['POST'])
@login_required
def email_suppliers(survey_id):
    northings = request.form.get('northing', type=str)
    eastings = request.form.get('easting', type=str)
    address = request.form.get('address', type=str)
    
    session_user_email = session.get('user_email')

    class SurveyEmailData:
        def __init__(self, address, e, n):
            try:
                self.id = survey_id
                self.site_address = address
                self.ng_coords_string = f"Easting: {e}, Northing: {n}"
            except:
                pass
            
    survey = SurveyEmailData(address, eastings, northings)
    
    suppliers_to_email = []

    class SupplierEmail:
        def __init__(self, supplier_id, supplier_name, template, first_name, last_name, email, title):
         self.id : int  = supplier_id
         self.name : str = supplier_name
         self.template : str = template
         self.contact_first_name : str = first_name
         self.contact_last_name : str  = last_name
         self.email_address : str = email
         self.title : str = title
        
        def get_supplier_email_data():
            supplier_email_data = text("""SELECT 
                                                sr.supplier_id as supplier_id, 
                                                sup.name as supplier_name,
                                                sup.template,
                                                sc.first_name,
                                                sc.last_name,
                                                sc.email,
                                                sc.title
                                            FROM surveys s
                                            INNER JOIN survey_responses sr
                                                ON sr.survey_id = s.id
                                            INNER JOIN suppliers sup
                                                ON sup.id = sr.supplier_id
                                            INNER JOIN supplier_contacts sc
                                                ON sc.Supplier_ID = sup.id
                                            WHERE s.id = :s_id
                                            AND sup.template <> '';""")

            supplier_result = db.session.execute(supplier_email_data, { 's_id': survey_id }).mappings().all()
            
            return [SupplierEmail(row['supplier_id'],row['supplier_name'],row['template'],row['first_name'],row['last_name'],row['email'],row['title']) for row in supplier_result]
            
            
    suppliers_to_email = SupplierEmail.get_supplier_email_data()

    mark_supplier_as_contacted = text("UPDATE survey_responses SET status = 100 WHERE supplier_id = :sup_id AND survey_id = :sur_id")
    
    try:
        success_sent = 0
        for supplier in suppliers_to_email:
            email_template_html = supplier.template
            
            email_data = {
                "{[{ first_name }]}": supplier.contact_first_name,
                "{[{ last_name }]}": supplier.contact_last_name,
                "{[{ supplier_name }]}": supplier.name,
                "{[{ national_grid }]}": survey.ng_coords_string,
                "{[{ address }]}": survey.site_address,
                "{[{ area }]}": "99999 m2", # TODO: get real area data
            }

            email_body = email_template_html
            for key, value in email_data.items():
                email_body = email_body.replace(key, str(value))
                
            message = Mail(
                from_email = session_user_email,
                to_emails = session_user_email, #TODO: switch to suppliers email
                #to_emails = supplier.email_address, #TODO: switch to suppliers email
                subject = f'Plant Enquiry - {survey.id}',
                html_content = email_body,)
            
            file_content = download_kml(survey_id)
            message_attachment = Attachment(file_content = file_content.response[0].decode('utf-8'), file_name = f'site location {survey_id}.kml', file_type='application/vnd.google-earth.kml+xml', disposition='attachment')
            
            message.attachment = message_attachment

            try:
                sg = SendGridAPIClient(current_app.config['SEND_GRID'])
                # sg.set_sendgrid_data_residency("eu")
                response = sg.send(message)
                if response.status_code == 202:
                    success_sent += 1
                    db.session.execute(mark_supplier_as_contacted, { 'sup_id': supplier.id, 'sur_id': survey_id})
                    db.session.commit()
            except Exception as e:
                flash(f"Something went wrong sending email to { supplier.name }; {e}", "danger")
        
        flash(f"Emails have been sent to {success_sent} supplier(s)", "success")
        return jsonify({'success': True})

    except Exception as e:
        flash(f"Emails couldn't be sent; An error occurred: {e}", "danger")
        return jsonify({'success': False}), 500

@survey_bp.route('/generate_draft/<int:survey_id>/<int:client_id>', methods=['GET'])
@login_required
def generate_first_draft(survey_id, client_id):
    try:
        base_path = current_app.config['UPLOAD_FOLDER']
        
        file_sql = text("SELECT file_path, filename, normalised_filename FROM survey_response_attachments WHERE survey_response_id = :survey_id")
    
        attachment_records = db.session.execute(file_sql, {'survey_id': survey_id}).mappings().all()

        if not attachment_records:
            flash('No PDF attachments found for this survey to merge.', 'warning')
            return "No PDF files to merge.", 404

        merger = PdfMerger()
        
        survey_data_sql = text("SELECT id, site_name, ST_Astext(area) as area, address from surveys WHERE id = :s_id")
        survey_data = db.session.execute(survey_data_sql, { 's_id': survey_id }).mappings().first()
        
        wkt_polygon = survey_data['area'].replace('POLYGON((', '')[:-2]
        coordinates = [[float(coord[0]), float(coord[1])] for coord in [point.split() for point in wkt_polygon.split(",")]]
        location = Polygon(coordinates).centroid
        
        for page in [True, False]:            
            image_file = "satellite_map.png" if page else "map.png"
            
            if not os.path.exists(os.path.join(base_path, f"client_{client_id}", f"survey_{survey_id}", image_file)): 
                print("generating maps")
                site_plan = generate_map_image(coordinates, survey_data['site_name'], survey_id, client_id,  page)
                
            site_image_path = os.path.join(base_path, f"client_{client_id}", f"survey_{survey_id}", image_file)
         
            # Convert the PNG image buffer to a base64-encoded string
            with open(site_image_path, 'rb') as image:
                img_b64 = base64.b64encode(image.read()).decode('utf-8')
            
            #img_bytes = site_plan.read()
            #img_b64 = base64.b64encode(img_bytes).decode('utf-8')

            html = render_template('siteplan.html', siteImage = img_b64, siteref= survey_data['id'], tilesource="Open Street maps" if page else "Arch GIS Online", addrees=survey_data['address'], eastings=location.x, northings=location.y)
        
            options = {
                    'enable-local-file-access': True,
                    'page-size': 'A4',
                    'orientation': 'Landscape',
                    'margin-top': '0.5in',
                    'margin-right': '0.5in',
                    'margin-bottom': '0.5in',
                    'margin-left': '0.5in'
                }

            pdf_bytes = pdfkit.from_string(html, output_path=False, options=options)
            merger.append(io.BytesIO(pdf_bytes))
        
        for record in attachment_records:
            full_path = os.path.join(base_path, record['file_path'], record['normalised_filename'])
            
            if os.path.exists(full_path):
                print(f"Merging file: {full_path}")
                merger.append(full_path)
            else:
                print(f"WARNING: File not found on disk: {full_path}")
            
        output_pdf_stream = io.BytesIO()
        merger.write(output_pdf_stream)
        merger.close()
        output_pdf_stream.seek(0)

        response = Response(output_pdf_stream, mimetype='application/pdf')
        response.headers['Content-Disposition'] = f'attachment; filename="survey_{survey_id}_draft.pdf"'
        
        flash('downloading draft', 'success')
        return response

    except Exception as e:
        flash(f'Something went wrong {e}', 'danger')
        return f"An error occurred while generating the PDF. {e}", 500
    
@survey_bp.route('/<int:survey_id>/kml')
@login_required
def download_kml(survey_id):
    """Generates and serves a KML file for a survey's polygon."""
    class Survey:
        def __init__(self):
            try:
                self.id = survey_id
                self.polygon_data = self.get_polygon()
            except:
                pass
        
        def get_polygon(self, simplified=True):    
            polygon_sql = text("""SELECT ST_ASTEXT(area) as area FROM surveys
                                    WHERE id = :survey
                                        UNION ALL
                                    SELECT ST_ASTEXT(area) as area FROM survey_requests
                                    WHERE id = :survey
                                    """)
            return db.session.execute(polygon_sql, {'survey': survey_id}).mappings().first()
            
    survey = Survey()
    polygon_data = survey.get_polygon()
    if polygon_data:
        coords_list = [f"{float(latlon.split(' ')[0])},{float(latlon.split(' ')[1])},0" for latlon in polygon_data['area'].replace('POLYGON((', '')[:-2].split(',')]
        coordinates_string = " ".join(coords_list)
    else:
        coordinates_string = ""

    kml_content = f"""<?xml version="1.0" encoding="utf-8" ?>
                        <kml xmlns="http://www.opengis.net/kml/2.2">
                        <Document id="root_doc">
                        <Schema name="Area for UILS{survey.id}" id="{survey.id}">
                        	<SimpleField name="id" type="float"></SimpleField>
                        </Schema>
                        <Folder><name>UILS{survey.id}</name>
                          <Placemark id="{survey.id}.1">
                        	<Style><LineStyle><color>ff0000ff</color></LineStyle><PolyStyle><fill>20</fill></PolyStyle></Style>
                        	<ExtendedData><SchemaData schemaUrl="#upload">
                        		<SimpleData name="id">{survey.id}</SimpleData>
                        	</SchemaData></ExtendedData>
                              <MultiGeometry><Polygon><outerBoundaryIs><LinearRing>
                              <coordinates>
                                {coordinates_string}
                              </coordinates></LinearRing></outerBoundaryIs></Polygon></MultiGeometry>
                          </Placemark>
                        </Folder>
                        </Document></kml>"""

    response = Response(kml_content, mimetype='application/vnd.google-earth.kml+xml')
    
    response.headers['Content-Disposition'] = f'attachment; filename="survey_{survey.id}.kml"'
    
    return response

@survey_bp.route('/surveys/<int:survey_id>/import-active-kml', methods=['POST'])
@login_required
def import_active_survey_kml(survey_id):
    try:
        if 'kml_file' not in request.files:
            return jsonify({'success': False, 'message': 'No file part in the request'}), 400

        file = request.files['kml_file']

        if file.filename == '' or not file.filename.lower().endswith('.kml'):
            return jsonify({'success': False, 'message': 'No selected file or file is not a KML'}), 400

        length, wkt_polygon = get_polygon_from_file(file)
        
        if wkt_polygon == "":
            return jsonify({'success': False, 'message': 'No polygon data could be extracted'}), 400


        polygon_update_sql = text("UPDATE surveys SET area = ST_GeomFromText(:poly)")

        db.session.execute(polygon_update_sql, {'poly': wkt_polygon})
        db.session.commit()

        return jsonify({'success': True, 'message': f'Successfully imported {length} coordinates.'})

    except Exception as e:
        print(f"Error parsing KML file: {e}")
        return jsonify({'success': False, 'message': f'Error parsing KML file. {e}'}), 500
        
    
@survey_bp.route('/surveys/<int:survey_id>/import-request-kml', methods=['POST'])
@login_required
def import_request_survey_kml(survey_id):
    try:
        if 'kml_file' not in request.files:
            return jsonify({'success': False, 'message': 'No file part in the request'}), 400

        file = request.files['kml_file']

        if file.filename == '' or not file.filename.lower().endswith('.kml'):
            return jsonify({'success': False, 'message': 'No selected file or file is not a KML'}), 400

        length, wkt_polygon = get_polygon_from_file(file)

        if wkt_polygon == "":
            return jsonify({'success': False, 'message': 'No polygon data could be extracted'}), 400

        polygon_update_sql = text("UPDATE survey_requests SET area = ST_GeomFromText(:poly)")

        db.session.execute(polygon_update_sql, {'poly': wkt_polygon})
        db.session.commit()

        return jsonify({'success': True, 'message': f'Successfully imported {length} coordinates.'})

    except Exception as e:
        print(f"Error parsing KML file: {e}")
        return jsonify({'success': False, 'message': f'Error parsing KML file. {e}'}), 500
    
def get_polygon_from_file(file):
    try:
        tree = parse_xml_safely(file)
        root = tree.getroot()

        # Find the coordinates string within the KML's XML structure
        # A simple namespace-agnostic way to find the tag
        coordinates_tag = root.find('.//{*}coordinates')
        if coordinates_tag is None:
            raise ValueError("Could not find a <coordinates> tag in the KML file.")

        coordinates_str = coordinates_tag.text.strip()

        new_polygon = []
        for pair in coordinates_str.split():
            try:
                lon, lat = map(float, pair.split(','))
                new_polygon.append([lon, lat])
            except:
                return ""
            
        return len(new_polygon), "POLYGON((" + ", ".join(f"{lon} {lat}" for lon, lat in new_polygon) + "))"
    except ValueError:
        return ""
    
def GenerateGeoJson(LongLatList, name):
    geometries = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": { "name": name },
                "geometry": {
                    "coordinates": [LongLatList],
                    "type": "Polygon"
                }
            }
        ]
    }

    return geometries


def generate_map_image(coordinates, siteName, s_id, c_id, satalite=False): 
    try:
        script_path = os.path.join(
            os.path.dirname(__file__),
            'generateMap.py'
        )
        input_data = {
            'coordinates': coordinates,
            'site_name': siteName,
            'satalite': satalite,
            'survey_id': s_id,
            'client_id': c_id
        }
        proc = subprocess.Popen(
            [sys.executable, script_path],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=os.environ.copy()  # Ensures the same environment variables
        )
        stdout, stderr = proc.communicate(json.dumps(input_data).encode('utf-8'))
        if proc.returncode != 0:
            raise RuntimeError(f"Map image subprocess failed: {stderr.decode('utf-8')}")
        img_bytes = base64.b64decode(stdout)
        return io.BytesIO(img_bytes)

    except Exception as e:
        flash(f"something went wrong generating a image of the area {e}", "danger")
        return e
    
    
@survey_bp.route('/playwright_install')
def playwright_install():
    import subprocess
    import os
    env = os.environ.copy()
    env["PLAYWRIGHT_BROWSERS_PATH"] = "0"
    result = subprocess.run(
        [sys.executable, "-m", "playwright", "install"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env
    )
    return f"STDOUT: {result.stdout.decode()}<br>STDERR: {result.stderr.decode()}"