import re

from flask import Blueprint, flash, redirect, render_template, request, url_for
from sqlalchemy import or_

from .. import db
from ..models import Course
from ..utils import like, protect, safe_commit

bp = Blueprint("courses", __name__, url_prefix="/courses")
protect(bp)

FIELDS = ["course_code", "course_name", "teacher_name", "credits"]
LABELS = {"course_code": "Course code", "course_name": "Course name",
          "teacher_name": "Teacher name", "credits": "Credits"}


def validate(form, current=None):
    data = {f: form.get(f, "").strip() for f in FIELDS}
    data["course_code"] = data["course_code"].upper()
    errors = {f: f"{LABELS[f]} is required." for f in FIELDS if not data[f]}
    if "course_code" not in errors:
        if not re.fullmatch(r"[A-Z0-9-]{2,20}", data["course_code"]):
            errors["course_code"] = "Use 2–20 letters, digits or hyphens."
        else:
            other = Course.query.filter_by(course_code=data["course_code"]).first()
            if other and (not current or other.id != current.id):
                errors["course_code"] = "This course code is already in use."
    for key in ("course_name", "teacher_name"):
        if key not in errors and len(data[key]) > 120:
            errors[key] = f"{LABELS[key]} must be 120 characters or fewer."
    if "credits" not in errors:
        if not data["credits"].isdigit() or not 1 <= int(data["credits"]) <= 30:
            errors["credits"] = "Credits must be a whole number from 1 to 30."
    return data, errors


@bp.route("/")
def index():
    q = request.args.get("q", "").strip()
    query = Course.query
    if q:
        term = like(q)
        query = query.filter(or_(Course.course_code.ilike(term, escape="\\"),
                                 Course.course_name.ilike(term, escape="\\"),
                                 Course.teacher_name.ilike(term, escape="\\")))
    return render_template("courses/list.html", courses=query.order_by(Course.course_code).all(), q=q)


def _form(course, data, errors, title):
    return render_template("courses/form.html", course=course, data=data, errors=errors, title=title)


@bp.route("/new", methods=["GET", "POST"])
def create():
    if request.method == "POST":
        data, errors = validate(request.form)
        if not errors:
            course = Course(**{**data, "credits": int(data["credits"])})
            db.session.add(course)
            if safe_commit():
                flash(f"Course {course.course_code} was added.", "success")
                return redirect(url_for("courses.index"))
            errors["course_code"] = "This course code is already in use."
        flash("Please fix the highlighted fields.", "error")
        return _form(None, data, errors, "Add course"), 400
    return _form(None, {}, {}, "Add course")


@bp.route("/<int:pk>/edit", methods=["GET", "POST"])
def edit(pk):
    course = db.get_or_404(Course, pk)
    if request.method == "POST":
        data, errors = validate(request.form, current=course)
        if not errors:
            for key, value in data.items():
                setattr(course, key, int(value) if key == "credits" else value)
            if safe_commit():
                flash(f"Course {course.course_code} was updated.", "success")
                return redirect(url_for("courses.index"))
            errors["course_code"] = "This course code is already in use."
        flash("Please fix the highlighted fields.", "error")
        return _form(course, data, errors, "Edit course"), 400
    return _form(course, {f: getattr(course, f) for f in FIELDS}, {}, "Edit course")


@bp.route("/<int:pk>/delete", methods=["POST"])
def delete(pk):
    course = db.get_or_404(Course, pk)
    code, n = course.course_code, len(course.grades)
    db.session.delete(course)
    db.session.commit()
    extra = f" and {n} grade record{'s' if n != 1 else ''}" if n else ""
    flash(f"Course {code}{extra} deleted.", "success")
    return redirect(url_for("courses.index"))
