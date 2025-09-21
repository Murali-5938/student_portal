
from app import create_app
from app.extensions import db
from app.models import User, Material, Assignment
from config import Config
from datetime import datetime, timedelta
import os

app = create_app(Config)

with app.app_context():
    db.drop_all()
    db.create_all()

    faculty = User(username='prof_john', email='john@example.com', role='faculty')
    faculty.set_password('password123')
    student = User(username='alice', email='alice@example.com', role='student')
    student.set_password('password123')

    db.session.add_all([faculty, student])
    db.session.commit()

    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    dummy_path = os.path.join(app.config['UPLOAD_FOLDER'], 'welcome.txt')
    with open(dummy_path, 'w') as f:
        f.write('Welcome to the Student Portal!')

    material = Material(title='Welcome Note', filename='welcome.txt', uploaded_by=faculty.id)
    db.session.add(material)

    assignment = Assignment(
        title='Intro Assignment',
        description='Write a 200 word introduction about yourself.',
        deadline=datetime.utcnow() + timedelta(days=7),
        posted_by=faculty.id
    )
    db.session.add(assignment)
    db.session.commit()
    print('Seed data created. Logins: john@example.com/password123  |  alice@example.com/password123')
