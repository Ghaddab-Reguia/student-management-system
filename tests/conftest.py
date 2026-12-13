import pytest

from app import create_app, db
from app.models import Course, Grade, Student, User


@pytest.fixture()
def app():
    app = create_app({"TESTING": True, "SECRET_KEY": "test-key", "CSRF_ENABLED": False,
                      "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
    with app.app_context():
        db.create_all()
        admin = User(username="admin", role="admin")
        admin.set_password("correct-horse")
        db.session.add(admin)
        db.session.commit()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def auth(client):
    client.post("/login", data={"username": "admin", "password": "correct-horse"})
    return client


@pytest.fixture()
def sample(app):
    """One student, one course, one grade of 14."""
    s = Student(student_id="S-001", full_name="Amina Belkacem", email="amina@uni.test",
                field_of_study="Computer Science", academic_year=3)
    c = Course(course_code="CS101", course_name="Algorithms", teacher_name="Dr. Mansouri", credits=6)
    db.session.add_all([s, c])
    db.session.flush()
    g = Grade(student_id=s.id, course_id=c.id, grade_value=14)
    db.session.add(g)
    db.session.commit()
    return s, c, g
