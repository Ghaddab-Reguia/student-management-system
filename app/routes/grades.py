import math
from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, url_for
from sqlalchemy import or_

from .. import db
from ..models import Course, Grade, Student
from ..utils import like, protect, safe_commit

bp = Blueprint("grades", __name__, url_prefix="/grades")
protect(bp)


def validate(form, current=None):
    data = {k: form.get(k, "").strip() for k in ("student_id", "course_id", "grade_value", "grade_date")}
    errors, parsed = {}, {}

    for key, model, label in (("student_id", Student, "student"), ("course_id", Course, "course")):
        if not data[key]:
            errors[key] = f"Choose a {label}."
        elif not data[key].isdigit() or not db.session.get(model, int(data[key])):
            errors[key] = f"Choose an existing {label}."
        else:
            parsed[key] = int(data[key])

    if not data["grade_value"]:
        errors["grade_value"] = "Grade is required."
    else:
        try:
            value = float(data["grade_value"].replace(",", "."))
            if not math.isfinite(value) or not 0 <= value <= 20:
                raise ValueError
            parsed["grade_value"] = round(value, 2)
        except ValueError:
            errors["grade_value"] = "Grade must be a number between 0 and 20."

    if not data["grade_date"]:
        errors["grade_date"] = "Date is required."
    else:
        try:
            parsed["grade_date"] = date.fromisoformat(data["grade_date"])
        except ValueError:
            errors["grade_date"] = "Enter a valid date."

    if "student_id" in parsed and "course_id" in parsed:
        dup = Grade.query.filter_by(student_id=parsed["student_id"], course_id=parsed["course_id"]).first()
        if dup and (not current or dup.id != current.id):
            errors["course_id"] = "This student already has a grade for this course. Edit that record instead."
    return data, parsed, errors


@bp.route("/")
def index():
    q = request.args.get("q", "").strip()
    query = Grade.query.join(Student).join(Course)
    if q:
        term = like(q)
        query = query.filter(or_(Student.full_name.ilike(term, escape="\\"),
                                 Student.student_id.ilike(term, escape="\\"),
                                 Course.course_code.ilike(term, escape="\\"),
                                 Course.course_name.ilike(term, escape="\\")))
    grades = query.order_by(Grade.grade_date.desc(), Grade.id.desc()).all()
    return render_template("grades/list.html", grades=grades, q=q)


def _form(grade, data, errors, title):
    return render_template(
        "grades/form.html", grade=grade, data=data, errors=errors, title=title,
        students=Student.query.order_by(Student.full_name).all(),
        courses=Course.query.order_by(Course.course_code).all(),
    )


@bp.route("/new", methods=["GET", "POST"])
def create():
    if request.method == "POST":
        data, parsed, errors = validate(request.form)
        if not errors:
            db.session.add(Grade(**parsed))
            if safe_commit():
                flash("Grade was added.", "success")
                return redirect(url_for("grades.index"))
            errors["course_id"] = "This student already has a grade for this course."
        flash("Please fix the highlighted fields.", "error")
        return _form(None, data, errors, "Add grade"), 400
    return _form(None, {"grade_date": date.today().isoformat()}, {}, "Add grade")


@bp.route("/<int:pk>/edit", methods=["GET", "POST"])
def edit(pk):
    grade = db.get_or_404(Grade, pk)
    if request.method == "POST":
        data, parsed, errors = validate(request.form, current=grade)
        if not errors:
            for key, value in parsed.items():
                setattr(grade, key, value)
            if safe_commit():
                flash("Grade was updated.", "success")
                return redirect(url_for("grades.index"))
            errors["course_id"] = "This student already has a grade for this course."
        flash("Please fix the highlighted fields.", "error")
        return _form(grade, data, errors, "Edit grade"), 400
    data = {"student_id": str(grade.student_id), "course_id": str(grade.course_id),
            "grade_value": f"{grade.grade_value:g}", "grade_date": grade.grade_date.isoformat()}
    return _form(grade, data, {}, "Edit grade")


@bp.route("/<int:pk>/delete", methods=["POST"])
def delete(pk):
    grade = db.get_or_404(Grade, pk)

    db.session.delete(grade)

    if safe_commit():
        flash("Grade deleted.", "success")
    else:
        flash("Unable to delete this grade. Please try again.", "error")

    return redirect(url_for("grades.index"))
