from flask import Blueprint, render_template
from sqlalchemy import func

from .. import db
from ..models import PASS_MARK, Course, Grade, Student
from ..utils import protect

bp = Blueprint("main", __name__)
protect(bp)


@bp.route("/")
def dashboard():
    total_students = db.session.query(func.count(Student.id)).scalar()
    total_courses = db.session.query(func.count(Course.id)).scalar()
    total_grades = db.session.query(func.count(Grade.id)).scalar()
    average = db.session.query(func.avg(Grade.grade_value)).scalar()
    recent = Student.query.order_by(Student.created_at.desc(), Student.id.desc()).limit(5).all()

    def count(*conditions):
        return db.session.query(func.count(Grade.id)).filter(*conditions).scalar()

    buckets = [
        ("0 – 4.99", count(Grade.grade_value < 5)),
        ("5 – 9.99", count(Grade.grade_value >= 5, Grade.grade_value < 10)),
        ("10 – 14.99", count(Grade.grade_value >= 10, Grade.grade_value < 15)),
        ("15 – 20", count(Grade.grade_value >= 15)),
    ]
    passed = count(Grade.grade_value >= PASS_MARK)
    pass_pct = round(passed * 100 / total_grades) if total_grades else 0
    return render_template(
        "dashboard.html", total_students=total_students, total_courses=total_courses,
        total_grades=total_grades, average=average, recent=recent, buckets=buckets,
        max_bucket=max(c for _, c in buckets) or 1, passed=passed,
        failed=total_grades - passed, pass_pct=pass_pct,
    )
