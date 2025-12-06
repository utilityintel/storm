from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify
from ..forms import SupplierEditForm # Import our new form
from collections import defaultdict
from sqlalchemy import text
from .. import db
from ..utils.decorators import login_required

supplier_bp = Blueprint(
    'supplier', 
    __name__, 
    url_prefix='/suppliers'
)

@supplier_bp.before_request
@login_required
def before_request():
    """Protects all the supplier routes."""
    pass


@supplier_bp.route('/')
def index():
    """Displays a list of all suppliers, grouped by type."""

    # This single, efficient query gets all suppliers, their type, and the counts of their zones and contacts.
    # It replaces the many small queries from the original template.
    sql = text("""
        SELECT
            s.id, s.name, s.notes, s.template, s.supplier_lsbud_member,
            st.id AS type_id,
            st.name AS type_name,
            (SELECT COUNT(*) FROM supplier_zones sz WHERE sz.supplier_id = s.id) AS zone_count,
            (SELECT COUNT(*) FROM supplier_contacts sc WHERE sc.supplier_id = s.id) AS contact_count
        FROM suppliers s
        JOIN supplier_types st ON s.supplier_type_id = st.id
        ORDER BY st.name, s.name;
    """)
    
    try:
        results = db.session.execute(sql).mappings().all()
    except Exception as e:
        print(f"Database query for suppliers failed: {e}")
        results = []

    # Restructure the flat list of suppliers into groups based on their type.
    supplier_groups = defaultdict(list)
    for supplier in results:
        # Pre-process the 'auto-email' logic here in Python
        supplier_dict = dict(supplier) # Convert from SQLAlchemy's Row object
        supplier_dict['can_auto_email'] = bool(supplier.template and supplier.contact_count > 0)
        supplier_groups[supplier.type_name].append(supplier_dict)
    
    return render_template('suppliers/index.html', supplier_groups=supplier_groups)


# Add placeholder routes for the links on the page
@supplier_bp.route('/create')
def create():
    return "This is the 'Add new supplier' page."

@supplier_bp.route('/<int:supplier_id>')
def show(supplier_id):
    """Shows a detailed view of a supplier with its zones and contacts."""
    class Type:
        def __init__(self, type):
            self.name = type

    class Zone:
        def __init__(self, id, poly):
            self.id = id
            self.polygon_data = poly

    class Contact:
        def __init__(self, first_name,last_name,email,phone):
            self.first_name = first_name
            self.last_name = last_name
            self.email = email
            self.phone = phone

    class Supplier:
        def __init__(self, id, fullname, notes, supplier_type, zones, contacts):
            try:
                self.id = id
                self.fullname = fullname
                self.notes = notes
                self.supplier_type = Type(supplier_type)
                self.zones = zones
                self.contacts = contacts
                
            except:
                pass
        #ID, polygon_data, first_name, last_name, email, phone ):
        def get_supplier_by_id(s_id):
            supplier_info = text("""SELECT
                                        s.id,
                                        s.fullname,
                                        s.notes,
                                        st.Name as supplier_type
                                    FROM suppliers s
                                    INNER JOIN  supplier_types st
                                        ON  st.ID = s.supplier_type_id
                                    WHERE s.id = :sup_id;""")

            supplier_zones_sql = text("SELECT sz.ID, ST_AsText(sz.Area) as polygon_data FROM supplier_zones sz WHERE sz.Supplier_ID = :sup_id;")
            supplier_contacts_sql = text("SELECT sc.first_name, sc.last_name, sc.email, sc.phone FROM supplier_contacts sc WHERE sc.Supplier_ID = :sup_id;")
            
            zone_rows = db.session.execute(supplier_zones_sql, { 'sup_id': s_id }).mappings().all()
            zones = [Zone(row['ID'], row['polygon_data']) for row in zone_rows]
            
            contact_rows = db.session.execute(supplier_contacts_sql, { 'sup_id': s_id }).mappings().all()
            contacts = [Contact(row['first_name'], row['last_name'], row['email'], row['phone']) for row in contact_rows]
            
            supplier_data = db.session.execute(supplier_info, { 'sup_id': s_id }).mappings().first()
            
            return Supplier(supplier_data['id'], supplier_data['fullname'], supplier_data['notes'], supplier_data['supplier_type'], zones, contacts)

    supplier = Supplier.get_supplier_by_id(supplier_id)

    coordinates =[]
    for zone in supplier.zones:
        wkt_polygon = zone.polygon_data.replace('POLYGON((', '')[:-2]
        coordinates.append([[float(coord[1]), float(coord[0])] for coord in [point.split() for point in wkt_polygon.split(",")]])

    context = {
        'supplier': supplier,
        'zone_polygons_data': coordinates
    }
    return render_template('suppliers/detail.html', **context)



# TODO: Add placeholder routes for edit_zone, delete_zone, add_contact, etc.

@supplier_bp.route('/<int:supplier_id>/edit', methods=['GET', 'POST'])
def edit(supplier_id):
    """Displays and handles the supplier edit form."""

    # --- MOCK DATA (Replace with your real database queries) ---
    class MockSupplier:
        id = supplier_id
        name, fullname = f"Supplier {supplier_id}", f"Supplier {supplier_id} Full Name"
        dispersement_cost, supplier_type_id = "15.00", 1
        supplier_lsbud_member = True
        notes = "<p>These are some notes about the supplier.</p>"
        template = "Hello {[{ first_name }]}, ..."

    supplier = MockSupplier()
    supplier_types = [(1, 'Electric'), (2, 'Gas'), (3, 'Water')]
    # --- END MOCK DATA ---

    form = SupplierEditForm()
    form.supplier_type_id.choices = supplier_types

    if form.validate_on_submit():
        # TODO: Add your database update logic here using the ORM
        # real_supplier = db.session.get_or_404(Supplier, supplier_id)
        # form.populate_obj(real_supplier)
        # db.session.commit()
        
        flash(f'Supplier "{form.name.data}" updated successfully.', 'success')
        return redirect(url_for('supplier.show', supplier_id=supplier.id))

    # For a GET request, populate the form with the supplier's current data
    if request.method == 'GET':
        form.name.data = supplier.name
        form.fullname.data = supplier.fullname
        form.dispersement_cost.data = supplier.dispersement_cost
        form.supplier_type_id.data = supplier.supplier_type_id
        form.supplier_lsbud_member.data = supplier.supplier_lsbud_member
        form.notes.data = supplier.notes
        form.template.data = supplier.template

    return render_template('suppliers/edit.html', form=form, supplier=supplier)