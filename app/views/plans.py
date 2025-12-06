from flask import Blueprint, render_template, flash, redirect, url_for
from collections import defaultdict
from sqlalchemy import text
from .. import db
from ..utils.decorators import login_required, roles_required
from ..forms import PlanCreateForm

# Note: In Laravel, these were called "Plans", so we'll name the blueprint 'plan' for consistency.
plan_bp = Blueprint('plan', __name__, url_prefix='/plans')

@plan_bp.before_request
@login_required
def before_request():
    """Protects all the plan/timescale routes."""
    pass


@plan_bp.route('/')
@plan_bp.before_request
@login_required
@roles_required('admin')
def index():
    """Displays a list of all plans/timescales, grouped by product."""

    # This single, efficient query joins products, the pivot table (product_plan),
    # and plans to get all data at once, avoiding the N+1 problem.
    # TODO: You may need to adjust the table names (products, plans, product_plan) to match your database.
    sql = text("""
          SELECT
            p.id as product_id,
            p.name as product_name,
            p.base_charge,
            pl.id as plan_id,
            pl.name as plan_name,
            pl.timescale,
            pp.charge as pivot_charge
        FROM products p
        JOIN plan_product pp ON p.id = pp.product_id
        JOIN plans pl ON pp.plan_id = pl.id
        ORDER BY p.name, pl.name;
    """)
    
    try:
        results = db.session.execute(sql).mappings().all()
    except Exception as e:
        print(f"Database query for plans/timescales failed: {e}")
        results = []

    # Restructure the flat list into groups based on the product.
    product_groups = defaultdict(lambda: {'base_charge': 0, 'timescales': []})
    for row in results:
        product_groups[row.product_name]['base_charge'] = row.base_charge
        product_groups[row.product_name]['timescales'].append({
            'id': row.plan_id,
            'name': row.plan_name,
            'timescale': row.timescale,
            # We do the cost calculation here in Python
            'total_cost': (row.base_charge or 0) + (row.pivot_charge or 0)
        })
    
    return render_template('plans/index.html', product_groups=product_groups)


# Add placeholder routes for the links on the page
@plan_bp.route('/<int:plan_id>')
def show(plan_id):
    """Shows a detailed view of a single plan/timescale."""

    # --- MOCK DATA (Replace with your real database queries) ---
    class MockPlan:
        id = plan_id
        name = f"Plan {plan_id}"
        timescale = "10 Working Days"
        cost = 50.00
    
    plan = MockPlan()

    # This would be a query for all product_scales related to this plan_id
    product_scales = [
        {'max_area': 10000, 'max_length': 100, 'charge': 10.00},
        {'max_area': 50000, 'max_length': 250, 'charge': 25.00},
    ]
    # --- END MOCK DATA ---

    context = {
        'plan': plan,
        'product_scales': product_scales,
    }

    return render_template('plans/detail.html', **context)


# Add placeholder routes for the Edit and Delete buttons
@plan_bp.route('/<int:plan_id>/edit')
def edit(plan_id):
    return f"This is the edit page for plan {plan_id}."

@plan_bp.route('/<int:plan_id>/destroy', methods=['POST'])
def destroy(plan_id):
    # TODO: Add logic to delete the plan
    flash(f"Plan {plan_id} has been deleted.", "success")
    return redirect(url_for('plan.index'))

@plan_bp.route('/create', methods=['GET', 'POST'])
def create():
    """Displays and handles the form for creating a new plan/timescale."""
    form = PlanCreateForm()

    if form.validate_on_submit():
        # TODO: Replace this with your actual Plan model
        # new_plan = Plan(
        #     name=form.name.data,
        #     timescale=form.timescale.data,
        #     cost=form.cost.data
        # )
        # db.session.add(new_plan)
        # db.session.commit()
        
        flash(f'Timescale "{form.name.data}" created successfully.', 'success')
        return redirect(url_for('plan.index'))

    return render_template('plans/create.html', form=form)