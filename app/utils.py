from flask_login import current_user
from sqlalchemy.exc import IntegrityError

from . import db, login_manager


def protect(blueprint):
    """Require a signed-in administrator for every route of a blueprint."""

    @blueprint.before_request
    def _require_login():
        if not current_user.is_authenticated:
            return login_manager.unauthorized()


def safe_commit():
    """Commit; on a database constraint error roll back and return False."""
    try:
        db.session.commit()
        return True
    except IntegrityError:
        db.session.rollback()
        return False


def like(term):
    escaped = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"
