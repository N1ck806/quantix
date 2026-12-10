from flask import Blueprint, abort, render_template, request

from app.library import FORMULA_GROUPS, REFERENCE, SECTION_MAP, SECTIONS

bp = Blueprint("library", __name__)

VIEWS = {
    "home": "library/_views/home.html",
    "formulas": "library/_views/formulas.html",
    "reference": "library/_views/reference.html",
}
SECTION_VIEW = "library/_views/section.html"


def _wants_fragment():
    return request.args.get("fragment") == "1" or request.headers.get("X-Library-Fragment") == "1"


def _render(view, template, page_title, **context):
    """Render a library view either as a fragment (for in-page switching) or as the full page."""
    context.update(
        sections=SECTIONS,
        formula_groups=FORMULA_GROUPS,
        reference=REFERENCE,
        active_view=view,
        view_template=template,
        page_title=page_title,
    )
    if _wants_fragment():
        return render_template(template, **context)
    return render_template("library/index.html", **context)


@bp.route("/", strict_slashes=False)
def index():
    return _render("home", VIEWS["home"], "Библиотека — Quantix")


@bp.route("/formulas")
def formulas():
    return _render("formulas", VIEWS["formulas"], "Формулы — Библиотека Quantix")


@bp.route("/reference")
def reference():
    return _render("reference", VIEWS["reference"], "Обозначения и справка — Библиотека Quantix")


@bp.route("/<slug>")
def section(slug):
    data = SECTION_MAP.get(slug)
    if data is None:
        abort(404)
    return _render(
        slug,
        SECTION_VIEW,
        f"{data['title']['ru']} — Библиотека Quantix",
        section=data,
        active_slug=slug,
    )
