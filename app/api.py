# app/api.py
import os
from flask import Blueprint, request, jsonify, current_app, session, flash
from werkzeug.utils import secure_filename
from .utils.decorators import login_required
from .models import ResponseAttachment # Import your models
from . import db

api_bp = Blueprint('api', __name__, url_prefix='/api/v1')

ALLOWED_EXTENSIONS = {'pdf', 'jpg', 'jpeg', 'png'}

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# Replace the Base64 version with this file-based upload handler
@api_bp.route('/surveys/responses/<int:response_id>/attachments', methods=['POST'])
@login_required
def upload_response_attachment(response_id):
    if 'attachment' not in request.files:
        return jsonify({'success': False, 'message': 'No file part in the request'}), 400
    
    file = request.files['attachment']
    client_id = request.form['client_id']
    survey_id = request.form['survey_id']
    supplier_id = request.form['supplier_id']

    if file.filename == '':
        return jsonify({'success': False, 'message': 'No selected file'}), 400

    if file and allowed_file(file.filename):
        
        base_upload_folder = current_app.config['UPLOAD_FOLDER']
        relative_path = os.path.join(f"client_{client_id}", f"survey_{survey_id}")
        full_upload_path = os.path.join(base_upload_folder, relative_path)

        os.makedirs(full_upload_path, exist_ok=True)
        
        safe_filename = secure_filename(file.filename)
        file.save(os.path.join(full_upload_path, safe_filename))

        new_attachment = ResponseAttachment(
            survey_response_id = response_id,
            supplier_id = supplier_id,
            user_id = session.get('user_id'),
            filename = file.filename,
            normalised_filename = safe_filename,
            size = os.path.getsize(os.path.join(full_upload_path, safe_filename)),
            type = file.mimetype,
            file_path = relative_path
        )
        db.session.add(new_attachment)
        db.session.commit()
        
        flash("File uploaded", 'success')
        return jsonify({
            'success': True
        })

        flash("File failed to uploaded", 'danger')
    return jsonify({'success': False, 'message': 'File type not allowed'}), 400