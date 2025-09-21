
import os
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app, send_from_directory
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from datetime import datetime
from ..extensions import db
from ..models import Material, Assignment, Submission

main_bp = Blueprint('main', __name__, template_folder='../templates')

def allowed_file(filename):
    if '.' not in filename:
        return False
    ext = filename.rsplit('.',1)[1].lower()
    return ext in current_app.config['ALLOWED_EXTENSIONS']

@main_bp.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    return redirect(url_for('auth.login'))

@main_bp.route('/dashboard')
@login_required
def dashboard():
    materials = Material.query.order_by(Material.uploaded_at.desc()).all()
    assignments = Assignment.query.order_by(Assignment.deadline.asc()).all()
    pending = []
    if current_user.role == 'student':
        for a in assignments:
            sub = Submission.query.filter_by(assignment_id=a.id, student_id=current_user.id).first()
            if sub is None and a.deadline >= datetime.utcnow():
                pending.append(a)
    return render_template('dashboard.html', materials=materials, assignments=assignments, pending=pending)

@main_bp.route('/uploads/<path:filename>')
@login_required
def uploaded_file(filename):
    return send_from_directory(current_app.config['UPLOAD_FOLDER'], filename, as_attachment=True)

@main_bp.route('/upload_material', methods=['GET','POST'])
@login_required
def upload_material():
    if current_user.role != 'faculty':
        flash('Only faculty can upload materials','danger')
        return redirect(url_for('main.dashboard'))
    if request.method == 'POST':
        title = request.form.get('title','').strip()
        file = request.files.get('file')
        if not title or not file:
            flash('Provide title and file','danger')
            return render_template('upload_material.html')
        if not allowed_file(file.filename):
            flash('File type not allowed','danger')
            return render_template('upload_material.html')
        filename = secure_filename(file.filename)
        save_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        if os.path.exists(save_path):
            name, ext = os.path.splitext(filename)
            filename = f"{name}_{int(datetime.utcnow().timestamp())}{ext}"
            save_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        file.save(save_path)
        material = Material(title=title, filename=filename, uploaded_by=current_user.id)
        db.session.add(material); db.session.commit()
        flash('Material uploaded','success')
        return redirect(url_for('main.dashboard'))
    return render_template('upload_material.html')

@main_bp.route('/assignments', methods=['GET','POST'])
@login_required
def assignments():
    if request.method == 'POST':
        if current_user.role != 'faculty':
            flash('Only faculty can post','danger')
            return redirect(url_for('main.assignments'))
        title = request.form.get('title','').strip()
        description = request.form.get('description','').strip()
        deadline_str = request.form.get('deadline')
        try:
            deadline = datetime.fromisoformat(deadline_str)
        except Exception:
            flash('Invalid deadline','danger')
            return render_template('assignments.html', assignments=Assignment.query.order_by(Assignment.deadline.asc()).all())
        if not title or not description:
            flash('Fill title and description','danger')
            return render_template('assignments.html')
        assignment = Assignment(title=title, description=description, deadline=deadline, posted_by=current_user.id)
        db.session.add(assignment); db.session.commit()
        flash('Assignment posted','success')
        return redirect(url_for('main.assignments'))
    assignments = Assignment.query.order_by(Assignment.deadline.asc()).all()
    return render_template('assignments.html', assignments=assignments)

@main_bp.route('/submit/<int:assignment_id>', methods=['GET','POST'])
@login_required
def submit_assignment(assignment_id):
    if current_user.role != 'student':
        flash('Only students can submit assignments','danger')
        return redirect(url_for('main.dashboard'))
    assignment = Assignment.query.get_or_404(assignment_id)
    existing = Submission.query.filter_by(assignment_id=assignment.id, student_id=current_user.id).first()
    if request.method == 'POST':
        content = request.form.get('content','').strip()
        file = request.files.get('file')
        filename = None
        if file and file.filename:
            if not allowed_file(file.filename):
                flash('File type not allowed','danger')
                return render_template('submit_assignment.html', assignment=assignment, existing=existing)
            filename = secure_filename(file.filename)
            save_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
            if os.path.exists(save_path):
                name, ext = os.path.splitext(filename)
                filename = f"{name}_{int(datetime.utcnow().timestamp())}{ext}"
                save_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
            file.save(save_path)
        if existing:
            existing.content = content or existing.content
            if filename:
                existing.filename = filename
            existing.submitted_at = datetime.utcnow()
            db.session.commit()
            flash('Submission updated','success')
        else:
            submission = Submission(assignment_id=assignment.id, student_id=current_user.id, content=content if content else None, filename=filename)
            db.session.add(submission); db.session.commit()
            flash('Assignment submitted','success')
        return redirect(url_for('main.dashboard'))
    return render_template('submit_assignment.html', assignment=assignment, existing=existing)

@main_bp.route('/submissions/<int:assignment_id>')
@login_required
def view_submissions(assignment_id):
    assignment = Assignment.query.get_or_404(assignment_id)
    if current_user.role != 'faculty':
        flash('Only faculty can view submissions','danger')
        return redirect(url_for('main.dashboard'))
    subs = Submission.query.filter_by(assignment_id=assignment.id).order_by(Submission.submitted_at.desc()).all()
    return render_template('view_submissions.html', submissions=subs, assignment=assignment)
