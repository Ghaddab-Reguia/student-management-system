from datetime import date, timedelta

import click

from . import db
from .models import Course, Grade, Student, User


def register_cli(app):
    @app.cli.command("init-db")
    def init_db():
        """Create all database tables (safe to run more than once)."""
        db.create_all()
        click.echo("Database ready.")

    @app.cli.command("create-admin")
    @click.option("--username", prompt=True)
    @click.password_option()
    def create_admin(username, password):
        """Create an administrator account."""
        username = username.strip()
        if not username:
            raise click.ClickException("Username cannot be empty.")
        if len(password) < 8:
            raise click.ClickException("Password must be at least 8 characters.")
        db.create_all()
        if User.query.filter_by(username=username).first():
            raise click.ClickException(f"User '{username}' already exists.")
        user = User(username=username, role="admin")
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        click.echo(f"Administrator '{username}' created.")

    @app.cli.command("seed-demo")
    def seed_demo():
        """Add a small demo dataset (flagged as demo records)."""
        if Student.query.filter_by(is_demo=True).first():
            raise click.ClickException("Demo data already exists. Run clear-demo first.")
        students = [
            ("DEMO-001", "Amina Belkacem", "Computer Science", 3),
            ("DEMO-002", "Yacine Merabet", "Computer Science", 4),
            ("DEMO-003", "Lina Haddad", "Software Engineering", 4),
            ("DEMO-004", "Omar Zidane", "Software Engineering", 2),
            ("DEMO-005", "Sara Benali", "Information Systems", 3),
            ("DEMO-006", "Karim Ouali", "Information Systems", 1),
        ]
        courses = [
            ("DEMO-CS101", "Algorithms", "Dr. Mansouri", 6),
            ("DEMO-DB201", "Databases", "Dr. Sahraoui", 5),
            ("DEMO-WB301", "Web Development", "Dr. Ouaar", 4),
            ("DEMO-NW202", "Computer Networks", "Dr. Tebib", 5),
        ]
        s_objs = [Student(student_id=i, full_name=n, email=f"{i.lower()}@demo.example.edu",
                          field_of_study=f, academic_year=y, is_demo=True)
                  for i, n, f, y in students]
        c_objs = [Course(course_code=c, course_name=n, teacher_name=t, credits=cr, is_demo=True)
                  for c, n, t, cr in courses]
        db.session.add_all(s_objs + c_objs)
        db.session.flush()
        values = [
            [15.5, 12, 17, 9], [8, 11.5, 13, 14], [18, 16.25, 19, 15],
            [9.5, 7, 12, 10], [13, 14.5, 10.5, 8.75], [6, 9, 11, 12],
        ]
        for si, s in enumerate(s_objs):
            for ci, c in enumerate(c_objs):
                db.session.add(Grade(student=s, course=c, grade_value=values[si][ci],
                                     grade_date=date.today() - timedelta(days=3 * (si + ci)),
                                     is_demo=True))
        db.session.commit()
        click.echo("Demo data added (6 students, 4 courses, 24 grades).")

    @app.cli.command("clear-demo")
    def clear_demo():
        """Remove only the demo records. Real records are not touched."""
        Grade.query.filter_by(is_demo=True).delete()
        for model in (Student, Course):
            for row in model.query.filter_by(is_demo=True).all():
                db.session.delete(row)  # also removes any real grades attached to it
        db.session.commit()
        click.echo("Demo data removed.")
