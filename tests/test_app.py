from datetime import date

import pytest
from click.testing import CliRunner

from app import create_app, db
from app.models import Course, Grade, Student, User

STUDENT = {"student_id": "S-100", "full_name": "Lina Haddad", "email": "lina@uni.test",
           "field_of_study": "Software Engineering", "academic_year": "4"}
COURSE = {"course_code": "DB201", "course_name": "Databases", "teacher_name": "Dr. Sahraoui", "credits": "5"}


# ---------- Authentication and access protection ----------
@pytest.mark.parametrize("path", ["/", "/students/", "/students/new", "/courses/", "/courses/new",
                                  "/grades/", "/grades/new"])
def test_pages_redirect_when_logged_out(client, path):
    r = client.get(path)
    assert r.status_code == 302 and "/login" in r.headers["Location"]


@pytest.mark.parametrize("path", ["/students/1/delete", "/courses/1/delete", "/grades/1/delete",
                                  "/students/new", "/logout"])
def test_post_requires_login(client, path):
    r = client.post(path, data=STUDENT)
    assert r.status_code == 302 and "/login" in r.headers["Location"]


def test_login_and_logout(client):
    r = client.post("/login", data={"username": "admin", "password": "correct-horse"})
    assert r.status_code == 302 and client.get("/").status_code == 200
    r = client.post("/logout")
    assert r.status_code == 302
    assert client.get("/").status_code == 302


def test_login_rejects_bad_password(client):
    r = client.post("/login", data={"username": "admin", "password": "nope"})
    assert r.status_code == 200 and b"Invalid username or password" in r.data
    assert client.get("/").status_code == 302


def test_password_is_hashed(app):
    user = User.query.filter_by(username="admin").first()
    assert user.password_hash != "correct-horse" and user.check_password("correct-horse")


def test_login_does_not_redirect_to_external_site(client):
    r = client.post("/login?next=https://evil.example", data={"username": "admin", "password": "correct-horse"})
    assert r.headers["Location"].endswith("/")
    assert "evil" not in r.headers["Location"]


def test_no_public_registration(client):
    assert client.get("/register").status_code == 404


def test_missing_secret_key_is_refused():
    with pytest.raises(RuntimeError):
        create_app({"SECRET_KEY": None})


def test_csrf_blocks_post_without_token():
    app = create_app({"TESTING": True, "SECRET_KEY": "k", "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
    with app.app_context():
        db.create_all()
        assert app.test_client().post("/login", data={"username": "a", "password": "b"}).status_code == 400


# ---------- Students ----------
def test_add_student(auth, app):
    r = auth.post("/students/new", data=STUDENT, follow_redirects=True)
    assert b"Lina Haddad" in r.data and Student.query.count() == 1
    assert Student.query.first().is_demo is False


def test_student_required_fields(auth):
    r = auth.post("/students/new", data={})
    assert r.status_code == 400 and r.data.count(b"is required.") == 5 and Student.query.count() == 0


def test_student_duplicate_id_and_email(auth, sample):
    r = auth.post("/students/new", data={**STUDENT, "student_id": "s-001"})
    assert b"student ID is already in use" in r.data
    r = auth.post("/students/new", data={**STUDENT, "email": "AMINA@uni.test"})
    assert b"email address is already in use" in r.data
    assert Student.query.count() == 1


@pytest.mark.parametrize("field,value", [("email", "not-an-email"), ("academic_year", "9"),
                                         ("academic_year", "abc"), ("student_id", "a b")])
def test_student_invalid_values(auth, field, value):
    assert auth.post("/students/new", data={**STUDENT, field: value}).status_code == 400
    assert Student.query.count() == 0


def test_edit_student(auth, sample):
    s, _, _ = sample
    r = auth.post(f"/students/{s.id}/edit", data={**STUDENT, "student_id": "S-001", "full_name": "Amina B."},
                  follow_redirects=True)
    assert b"Amina B." in r.data
    assert db.session.get(Student, s.id).full_name == "Amina B."


def test_edit_student_keeps_own_id_and_email(auth, sample):
    s, _, _ = sample
    r = auth.post(f"/students/{s.id}/edit", data={**STUDENT, "student_id": "S-001", "email": "amina@uni.test"})
    assert r.status_code == 302


def test_edit_student_cannot_take_other_email(auth, sample):
    auth.post("/students/new", data=STUDENT)
    other = Student.query.filter_by(student_id="S-100").first()
    r = auth.post(f"/students/{other.id}/edit", data={**STUDENT, "email": "amina@uni.test"})
    assert r.status_code == 400


def test_search_students(auth, sample):
    auth.post("/students/new", data=STUDENT)
    for term, expected in [("lina", b"Lina Haddad"), ("S-001", b"Amina Belkacem"), ("amina@uni", b"Amina Belkacem")]:
        assert expected in auth.get(f"/students/?q={term}").data
    r = auth.get("/students/?q=lina")
    assert b"Amina Belkacem" not in r.data
    assert b"No matching students" in auth.get("/students/?q=zzz").data


def test_search_treats_percent_literally(auth, sample):
    assert b"No matching students" in auth.get("/students/?q=%25").data


def test_delete_student_removes_grades(auth, sample):
    s, _, _ = sample
    r = auth.post(f"/students/{s.id}/delete", follow_redirects=True)
    assert b"deleted" in r.data
    assert Student.query.count() == 0 and Grade.query.count() == 0 and Course.query.count() == 1


def test_student_empty_state(auth):
    assert b"No students yet" in auth.get("/students/").data


def test_unknown_student_404(auth):
    assert auth.get("/students/999/edit").status_code == 404


# ---------- Courses ----------
def test_add_edit_delete_course(auth):
    assert auth.post("/courses/new", data=COURSE).status_code == 302
    course = Course.query.first()
    assert course.credits == 5
    auth.post(f"/courses/{course.id}/edit", data={**COURSE, "course_name": "Advanced Databases"})
    assert db.session.get(Course, course.id).course_name == "Advanced Databases"
    auth.post(f"/courses/{course.id}/delete")
    assert Course.query.count() == 0


def test_course_validation(auth, sample):
    assert auth.post("/courses/new", data={}).status_code == 400
    assert b"already in use" in auth.post("/courses/new", data={**COURSE, "course_code": "cs101"}).data
    for bad in ("0", "-2", "x", "99"):
        assert auth.post("/courses/new", data={**COURSE, "credits": bad}).status_code == 400
    assert Course.query.count() == 1


def test_search_courses(auth, sample):
    auth.post("/courses/new", data=COURSE)
    assert b"Databases" in auth.get("/courses/?q=sahraoui").data
    assert b"Algorithms" not in auth.get("/courses/?q=DB2").data
    assert b"No matching courses" in auth.get("/courses/?q=zzz").data


def test_delete_course_removes_grades(auth, sample):
    _, c, _ = sample
    auth.post(f"/courses/{c.id}/delete")
    assert Course.query.count() == 0 and Grade.query.count() == 0 and Student.query.count() == 1


# ---------- Grades ----------
def grade_data(s, c, value="15", day=None):
    return {"student_id": str(s.id), "course_id": str(c.id), "grade_value": value,
            "grade_date": (day or date.today()).isoformat()}


def make_pair(auth):
    auth.post("/students/new", data=STUDENT)
    auth.post("/courses/new", data=COURSE)
    return Student.query.first(), Course.query.first()


def test_add_grade_and_status(auth):
    s, c = make_pair(auth)
    assert auth.post("/grades/new", data=grade_data(s, c, "12.5")).status_code == 302
    page = auth.get("/grades/").data
    assert b"12.50" in page and b"Passed" in page


@pytest.mark.parametrize("value,label", [("10", b"Passed"), ("9.99", b"Failed"), ("0", b"Failed"), ("20", b"Passed")])
def test_pass_fail_boundaries(auth, value, label):
    s, c = make_pair(auth)
    auth.post("/grades/new", data=grade_data(s, c, value))
    assert label in auth.get("/grades/").data


@pytest.mark.parametrize("value", ["-1", "20.01", "abc", "", "nan", "inf", "1e999"])
def test_invalid_grade_values(auth, value):
    s, c = make_pair(auth)
    assert auth.post("/grades/new", data=grade_data(s, c, value)).status_code == 400
    assert Grade.query.count() == 0


def test_grade_requires_existing_student_course_and_date(auth):
    s, c = make_pair(auth)
    assert b"existing student" in auth.post("/grades/new", data={**grade_data(s, c), "student_id": "999"}).data
    assert b"existing course" in auth.post("/grades/new", data={**grade_data(s, c), "course_id": "999"}).data
    assert b"valid date" in auth.post("/grades/new", data={**grade_data(s, c), "grade_date": "31/02/2026"}).data
    assert b"Choose a student" in auth.post("/grades/new", data={}).data
    assert Grade.query.count() == 0


def test_duplicate_grade_rejected(auth, sample):
    s, c, _ = sample
    r = auth.post("/grades/new", data=grade_data(s, c, "18"))
    assert r.status_code == 400 and b"already has a grade" in r.data and Grade.query.count() == 1


def test_database_enforces_grade_rules(app, sample):
    from sqlalchemy.exc import IntegrityError
    s, c, _ = sample
    for bad in (Grade(student_id=s.id, course_id=c.id, grade_value=5),      # duplicate pair
                Grade(student_id=s.id, course_id=999, grade_value=5),       # missing course
                Grade(student_id=s.id, course_id=c.id + 1, grade_value=25)):  # out of range
        db.session.add(bad)
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()


def test_edit_grade(auth, sample):
    s, c, g = sample
    r = auth.post(f"/grades/{g.id}/edit", data=grade_data(s, c, "8"), follow_redirects=True)
    assert b"Failed" in r.data and db.session.get(Grade, g.id).grade_value == 8


def test_edit_grade_form_prefilled(auth, sample):
    _, _, g = sample
    assert b'value="14"' in auth.get(f"/grades/{g.id}/edit").data


def test_delete_grade_keeps_student_and_course(auth, sample):
    _, _, g = sample
    auth.post(f"/grades/{g.id}/delete")
    assert Grade.query.count() == 0 and Student.query.count() == 1 and Course.query.count() == 1


def test_search_grades(auth, sample):
    assert b"Amina Belkacem" in auth.get("/grades/?q=amina").data
    assert b"Amina Belkacem" in auth.get("/grades/?q=algor").data
    assert b"Amina Belkacem" in auth.get("/grades/?q=CS101").data
    assert b"No matching grades" in auth.get("/grades/?q=zzz").data


def test_grade_form_needs_students_and_courses(auth):
    assert b"at least one student and one course" in auth.get("/grades/new").data


# ---------- Dashboard ----------
def test_dashboard_empty(auth):
    page = auth.get("/").data
    assert b"No students yet" in page and b"No grades yet" in page


def test_dashboard_statistics_update(auth):
    s, c = make_pair(auth)
    auth.post("/courses/new", data={**COURSE, "course_code": "NW1"})
    c2 = Course.query.filter_by(course_code="NW1").first()
    auth.post("/grades/new", data=grade_data(s, c, "16"))
    auth.post("/grades/new", data=grade_data(s, c2, "8"))
    page = auth.get("/").data
    assert b"12.00" in page                      # (16 + 8) / 2
    assert b"50%" in page and b"Lina Haddad" in page
    auth.post(f"/students/{s.id}/delete")        # cascade: stats drop back
    page = auth.get("/").data
    assert b"No grades yet" in page and b"12.00" not in page


def test_dashboard_counts(auth, app):
    for i in range(7):
        db.session.add(Student(student_id=f"X-{i}", full_name=f"Student {i}", email=f"s{i}@u.test",
                               field_of_study="CS", academic_year=1))
    db.session.commit()
    page = auth.get("/").data.decode()
    assert "<strong>7</strong>" in page
    assert page.count("Student 6") == 1 and "Student 0" not in page   # only the 5 most recent


# ---------- CLI ----------
def test_cli_create_admin_and_demo(tmp_path):
    app = create_app({"TESTING": True, "SECRET_KEY": "k", "CSRF_ENABLED": False,
                      "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 't.db'}"})
    runner = app.test_cli_runner()
    assert runner.invoke(args=["create-admin", "--username", "boss"], input="longenough1\nlongenough1\n").exit_code == 0
    assert runner.invoke(args=["create-admin", "--username", "boss"], input="longenough1\nlongenough1\n").exit_code != 0
    assert runner.invoke(args=["create-admin", "--username", "x"], input="short\nshort\n").exit_code != 0
    with app.app_context():
        assert User.query.one().check_password("longenough1")
        assert runner.invoke(args=["seed-demo"]).exit_code == 0
        assert Student.query.count() == 6 and Grade.query.count() == 24
        db.session.add(Student(student_id="REAL-1", full_name="Real", email="r@u.test", field_of_study="CS", academic_year=1))
        db.session.commit()
        assert runner.invoke(args=["seed-demo"]).exit_code != 0
        assert runner.invoke(args=["clear-demo"]).exit_code == 0
        assert [s.student_id for s in Student.query.all()] == ["REAL-1"] and Grade.query.count() == 0


def test_demo_records_are_labelled(auth, app):
    CliRunner()  # noqa
    assert app.test_cli_runner().invoke(args=["seed-demo"]).exit_code == 0
    assert b"Demo" in auth.get("/students/").data
