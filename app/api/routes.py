
from flask import Blueprint, request, current_app
from flask_restful import Api, Resource, fields, marshal_with
from ..extensions import db
from ..models import Material, Assignment, Submission
from werkzeug.utils import secure_filename
import os
from datetime import datetime

api_bp = Blueprint('api', __name__)
api = Api(api_bp)

material_fields = {
    'id': fields.Integer,
    'title': fields.String,
    'filename': fields.String,
    'uploaded_by': fields.Integer,
    'uploaded_at': fields.String
}

assignment_fields = {
    'id': fields.Integer,
    'title': fields.String,
    'description': fields.String,
    'deadline': fields.String,
    'posted_by': fields.Integer,
    'posted_at': fields.String
}

submission_fields = {
    'id': fields.Integer,
    'assignment_id': fields.Integer,
    'student_id': fields.Integer,
    'content': fields.String,
    'filename': fields.String,
    'submitted_at': fields.String
}

class MaterialList(Resource):
    @marshal_with(material_fields)
    def get(self):
        return Material.query.order_by(Material.uploaded_at.desc()).all(), 200

    def post(self):
        if 'file' not in request.files:
            return {'message':'file required'},400
        file = request.files['file']
        title = request.form.get('title') or file.filename
        filename = secure_filename(file.filename)
        save_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        if os.path.exists(save_path):
            name, ext = os.path.splitext(filename)
            filename = f"{name}_{int(datetime.utcnow().timestamp())}{ext}"
            save_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        file.save(save_path)
        mat = Material(title=title, filename=filename, uploaded_by=int(request.form.get('uploaded_by',0)))
        db.session.add(mat); db.session.commit()
        return {'message':'created','id':mat.id},201

class AssignmentList(Resource):
    @marshal_with(assignment_fields)
    def get(self):
        return Assignment.query.order_by(Assignment.deadline.asc()).all(),200

    def post(self):
        data = request.get_json(force=True)
        title = data.get('title'); description = data.get('description'); deadline = data.get('deadline'); posted_by = data.get('posted_by')
        if not (title and description and deadline and posted_by):
            return {'message':'missing fields'},400
        try:
            deadline_dt = datetime.fromisoformat(deadline)
        except:
            return {'message':'invalid deadline, use ISO'},400
        asn = Assignment(title=title, description=description, deadline=deadline_dt, posted_by=posted_by)
        db.session.add(asn); db.session.commit()
        return {'message':'created','id':asn.id},201

class SubmissionList(Resource):
    @marshal_with(submission_fields)
    def get(self):
        return Submission.query.order_by(Submission.submitted_at.desc()).all(),200

    def post(self):
        if request.is_json:
            data = request.get_json()
            s = Submission(assignment_id=data.get('assignment_id'), student_id=data.get('student_id'), content=data.get('content'))
            db.session.add(s); db.session.commit()
            return {'message':'created','id':s.id},201
        else:
            file = request.files.get('file')
            filename = None
            if file and file.filename:
                filename = secure_filename(file.filename)
                path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
                file.save(path)
            s = Submission(assignment_id=request.form.get('assignment_id'), student_id=request.form.get('student_id'), content=request.form.get('content'), filename=filename)
            db.session.add(s); db.session.commit()
            return {'message':'created','id':s.id},201

api.add_resource(MaterialList, '/materials')
api.add_resource(AssignmentList, '/assignments')
api.add_resource(SubmissionList, '/submissions')
