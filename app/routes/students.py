import re

from flask import Blueprint, flash, redirect, render_template, request, url_for
from sqlalchemy import or_

from .. import db
from ..models import Student
from ..utils import like, protect, safe_commit

bp = Blueprint("students", __name__, url_prefix="/students")
protect(bp)

FIELDS = ["student_id", "full_name", "email", "field_of_study", "academic_year"]
LABELS = {"student_id": "Student ID", "full_name": "Full name", "email": "Email",
          "field_of_study": "Field of study", "academic_year": "Academic year"}
YEARS = {1: "1st year", 2: "2nd year", 3: "3rd year", 4: "4th year", 5: "5th year"}
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def validate(form, current=None):
    data = {f: form.get(f, "").strip() for f in FIELDS}
    data["student_id"] = data["student_id"].upper()
    data["email"] = data["email"].lower()
    errors = {f: f"{LABELS[f]} is required." for f in FIELDS if not data[f]}
    current_id = current.id if current else None

    if "student_id" not in errors:
        if not re.fullmatch(r"[A-Z0-9-]{3,20}", data["student_id"]):
            errors["student_id"] = "Use 3–20 letters, digits or hyphens."
        else:
            other = Student.query.filter_by(student_id=data["student_id"]).first()
            if other and other.id != current_id:
                errors["student_id"] = "This student ID is already in use."
    if "full_name" not in errors and len(data["full_name"]) > 120:
        errors["full_name"] = "Full name must be 120 characters or fewer."
    if "email" not in errors:
        if not EMAIL_RE.match(data["email"]) or len(data["email"]) > 120:
            errors["email"] = "Enter a valid email address."
        else:
            other = Student.query.filter_by(email=data["email"]).first()
            if other and other.id != current_id:
                errors["email"] = "This email address is already in use."
    if "field_of_study" not in errors and len(data["field_of_study"]) > 100:
        errors["field_of_study"] = "Field of study must be 100 characters or fewer."
    if "academic_year" not in errors:
        if not data["academic_year"].isdigit() or int(data["academic_year"]) not in YEARS:
            errors["academic_year"] = "Choose a year from 1 to 5."
    return data, errors


@bp.route("/")
def index():
    q = request.args.get("q", "").strip()
    query = Student.query
    if q:
        term = like(q)
        query = query.filter(or_(Student.full_name.ilike(term, escape="\\"),
                                 Student.student_id.ilike(term, escape="\\"),
                                 Student.email.ilike(term, escape="\\")))
    students = query.order_by(Student.full_name).all()
    return render_template("students/list.html", students=students, q=q, years=YEARS)


def _form(student, data, errors, title):
    return render_template("students/form.html", student=student, data=data,
                           errors=errors, years=YEARS, title=title)


@bp.route("/new", methods=["GET", "POST"])
def create():
    if request.method == "POST":
        data, errors = validate(request.form)
        if not errors:
            student = Student(**{**data, "academic_year": int(data["academic_year"])})
            db.session.add(student)
            if safe_commit():
                flash(f"Student {student.full_name} was added.", "success")
                return redirect(url_for("students.index"))
            errors["student_id"] = "This student ID or email is already in use."
        flash("Please fix the highlighted fields.", "error")
        return _form(None, data, errors, "Add student"), 400
    return _form(None, {}, {}, "Add student")


@bp.route("/<int:pk>/edit", methods=["GET", "POST"])
def edit(pk):
    student = db.get_or_404(Student, pk)
    if request.method == "POST":
        data, errors = validate(request.form, current=student)
        if not errors:
            for key, value in data.items():
                setattr(student, key, int(value) if key == "academic_year" else value)
            if safe_commit():
                flash(f"Student {student.full_name} was updated.", "success")
                return redirect(url_for("students.index"))
            errors["student_id"] = "This student ID or email is already in use."
        flash("Please fix the highlighted fields.", "error")
        return _form(student, data, errors, "Edit student"), 400
    data = {f: getattr(student, f) for f in FIELDS}
    return _form(student, data, {}, "Edit student")


@bp.route("/<int:pk>/delete", methods=["POST"])
def delete(pk):
    student = db.get_or_404(Student, pk)
    name, n = student.full_name, len(student.grades)

    db.session.delete(student)

    if safe_commit():
        extra = f" and {n} grade record{'s' if n != 1 else ''}" if n else ""
        flash(f"Student {name}{extra} deleted.", "success")
    else:
        flash("Unable to delete this student. Please try again.", "error")

    return redirect(url_for("students.index"))
