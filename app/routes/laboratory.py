from flask import Blueprint, render_template

bp = Blueprint("laboratory", __name__)


@bp.route("/", strict_slashes=False)
def index():
    return render_template("laboratory/index.html")
