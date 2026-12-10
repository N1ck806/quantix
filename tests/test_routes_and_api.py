"""Smoke tests for pages, library routes and calculation API."""

import glob
import json
import os
import re
import sys
import uuid

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import create_app
from app.library import SECTIONS
from app.models.user import User


@pytest.fixture(scope="module")
def client():
    app = create_app()
    app.config.update(TESTING=True)
    with app.test_client() as test_client:
        yield test_client


def test_home_page(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "Quantix" in response.get_data(as_text=True)


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["ok"] is True
    assert payload["status"] == "healthy"


def test_library_index(client):
    response = client.get("/library")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "library-grid" in html
    assert "Математическая библиотека" in html


@pytest.mark.parametrize("slug", [section["slug"] for section in SECTIONS])
def test_library_sections(client, slug):
    response = client.get(f"/library/{slug}")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert 'id="theory"' in html
    assert 'id="concepts"' in html
    assert 'id="formulas"' in html


def test_library_formulas_and_reference(client):
    formulas = client.get("/library/formulas")
    reference = client.get("/library/reference")
    assert formulas.status_code == 200
    assert reference.status_code == 200
    assert 'id="formula-search"' in formulas.get_data(as_text=True)
    assert 'id="notation"' in reference.get_data(as_text=True)


def test_laboratory_and_settings(client):
    laboratory = client.get("/laboratory")
    settings = client.get("/settings")
    assert laboratory.status_code == 200
    assert settings.status_code == 200
    html = laboratory.get_data(as_text=True)
    for tool_id in ("matrix", "matrix-ops", "matrix-system", "calc-deriv", "calc-limit",
                    "reg-poly", "planimetry", "stereometry", "prob-bayes", "num-ode"):
        assert f'id="{tool_id}"' in html

    settings_html = settings.get_data(as_text=True)
    assert "css/laboratory.css" in settings_html
    assert "<h1" in settings_html
    assert 'id="nav-toggle"' in client.get("/").get_data(as_text=True)


def test_library_tool_links_have_laboratory_targets(client):
    laboratory = client.get("/laboratory").get_data(as_text=True)
    lab_ids = set(re.findall(r'id="([^"]+)"', laboratory))
    for section in SECTIONS:
        for tool in section["tools"]:
            assert tool["id"] in lab_ids, f"Missing laboratory target #{tool['id']}"



def test_laboratory_has_visualization_surfaces(client):
    html = client.get("/laboratory").get_data(as_text=True)
    for svg_id in ("func-svg", "vec-svg", "sym-svg"):
        assert f'id="{svg_id}"' in html
    page = client.get("/nope")
    assert page.status_code == 404
    assert "Страница не найдена" in page.get_data(as_text=True)

    missing_section = client.get("/library/unknown-section")
    assert missing_section.status_code == 404

    api = client.get("/api/unknown-endpoint")
    assert api.status_code == 404
    assert api.get_json()["ok"] is False


def test_matrix_operations(client):
    add = client.post("/api/matrix/operations", json={
        "a": "1 2\n3 4", "op": "add", "b": "5 6\n7 8",
    })
    assert add.status_code == 200
    assert add.get_json()["data"]["matrix"] == [[6.0, 8.0], [10.0, 12.0]]

    scalar = client.post("/api/matrix/operations", json={
        "a": "1 2\n3 4", "op": "scalar", "scalar": 2,
    })
    assert scalar.status_code == 200
    assert scalar.get_json()["data"]["matrix"] == [[2.0, 4.0], [6.0, 8.0]]

    bad = client.post("/api/matrix/operations", json={"a": "1 2\n3 4", "op": "wat"})
    assert bad.status_code == 400
    assert bad.get_json()["ok"] is False


def test_matrix_system(client):
    response = client.post("/api/matrix/system", json={
        "a": "2 1\n1 3", "b": [5, 10],
    })
    assert response.status_code == 200
    data = response.get_json()["data"]
    assert data["kind"] == "unique"
    solution = {item["variable"]: item["value"] for item in data["solution"]}
    assert solution == {"x1": "1", "x2": "3"}
    assert data["rank_a"] == 2
    assert data["check_ok"] is True


def test_calculus_endpoints(client):
    derivative = client.post("/api/calculus/derivative", json={"expr": "x**3", "point": 2})
    assert derivative.status_code == 200
    assert derivative.get_json()["data"]["value"] == pytest.approx(12.0)

    integral = client.post("/api/calculus/integral", json={"expr": "x", "a": 0, "b": 2})
    assert integral.status_code == 200
    assert integral.get_json()["data"]["value"] == pytest.approx(2.0)

    limit = client.post("/api/calculus/limit", json={
        "expr": "sin(x)/x", "point": 0, "direction": "both",
    })
    assert limit.status_code == 200
    assert limit.get_json()["data"]["equal"] is True

    analyze = client.post("/api/calculus/analyze", json={
        "expr": "x**2 - 1", "x_min": -5, "x_max": 5,
    })
    assert analyze.status_code == 200
    data = analyze.get_json()["data"]
    assert sorted(data["zeros"]) == pytest.approx([-1.0, 1.0])
    assert data["extrema"][0]["kind"] == "min"
    assert data["extrema"][0]["x"] == pytest.approx(0.0)


def test_regression_and_vectors(client):
    regression = client.post("/api/regression/polynomial", json={
        "x": "0 1 2 3", "y": "1 3 5 7", "degree": 1,
    })
    assert regression.status_code == 200
    data = regression.get_json()["data"]
    assert data["coefficients"] == pytest.approx([1.0, 2.0])
    assert data["r2"] == pytest.approx(1.0)

    vectors = client.post("/api/vector/operations", json={
        "u": [1, 0, 0], "v": [0, 1, 0],
    })
    assert vectors.status_code == 200
    data = vectors.get_json()["data"]
    assert data["dot"] == pytest.approx(0.0)
    assert data["cross"] == pytest.approx([0.0, 0.0, 1.0])
    assert data["orthogonal"] is True
    assert data["angle_deg"] == pytest.approx(90.0)


def test_geometry_endpoints(client):
    analyze = client.post("/api/geometry/analyze", json={
        "p": [1, 1, 0], "a": [0, 0, 0], "b": [2, 0, 0],
    })
    assert analyze.status_code == 200
    data = analyze.get_json()["data"]
    assert data["distance_ab"] == pytest.approx(2.0)
    assert data["midpoint_ab"] == pytest.approx([1.0, 0.0, 0.0])
    assert data["triangle_area_abp"] == pytest.approx(1.0)

    triangle = client.post("/api/geometry/planimetry", json={
        "shape": "triangle", "a": 3, "b": 4, "c": 5,
    })
    assert triangle.status_code == 200
    data = triangle.get_json()["data"]
    assert data["area"] == pytest.approx(6.0)
    assert data["perimeter"] == pytest.approx(12.0)
    assert data["angle_kind"] == "right"

    circle = client.post("/api/geometry/planimetry", json={"shape": "circle", "r": 2})
    assert circle.status_code == 200
    assert circle.get_json()["data"]["area"] == pytest.approx(4 * 3.141592653589793)

    sphere = client.post("/api/geometry/stereometry", json={"shape": "sphere", "r": 1})
    assert sphere.status_code == 200
    assert sphere.get_json()["data"]["volume"] == pytest.approx(4 / 3 * 3.141592653589793)

    box = client.post("/api/geometry/stereometry", json={
        "shape": "box", "a": 1, "b": 2, "c": 3,
    })
    assert box.status_code == 200
    assert box.get_json()["data"]["volume"] == pytest.approx(6.0)


def test_probability_endpoints(client):
    binomial = client.post("/api/probability/binomial", json={"n": 10, "k": 3, "p": 0.5})
    assert binomial.status_code == 200
    assert binomial.get_json()["data"]["coefficient"] == 120

    normal = client.post("/api/probability/normal", json={"x": 0, "mu": 0, "sigma": 1})
    assert normal.status_code == 200
    assert normal.get_json()["data"]["cdf"] == pytest.approx(0.5)

    stats = client.post("/api/probability/stats", json={"data": [1, 2, 2, 3, 4]})
    assert stats.status_code == 200
    data = stats.get_json()["data"]
    assert data["mean"] == pytest.approx(2.4)
    assert data["median"] == pytest.approx(2.0)
    assert data["mode"] == [2.0]

    combinatorics = client.post("/api/probability/combinatorics", json={"n": 5, "k": 2})
    assert combinatorics.status_code == 200
    assert combinatorics.get_json()["data"]["combinations"] == 10

    bayes = client.post("/api/probability/bayes", json={
        "prior": 0.01, "sensitivity": 0.9, "specificity": 0.95,
    })
    assert bayes.status_code == 200
    assert 0 < bayes.get_json()["data"]["posterior"] < 1

    simulation = client.post("/api/probability/simulate", json={
        "n": 10, "p": 0.5, "trials": 100, "seed": 42,
    })
    assert simulation.status_code == 200
    data = simulation.get_json()["data"]
    assert len(data["counts"]) == 11
    assert sum(data["counts"]) == 100


def test_numerical_endpoints(client):
    bisection = client.post("/api/numerical/bisection", json={
        "expr": "x**2 - 2", "a": 0, "b": 2,
    })
    assert bisection.status_code == 200
    assert bisection.get_json()["data"]["root"] == pytest.approx(2 ** 0.5, rel=1e-6)

    newton = client.post("/api/numerical/newton", json={
        "expr": "x**2 - 2", "df_expr": "2*x", "x0": 1,
    })
    assert newton.status_code == 200
    assert newton.get_json()["data"]["root"] == pytest.approx(2 ** 0.5, rel=1e-6)

    integrate = client.post("/api/numerical/integrate", json={
        "expr": "x**2", "a": 0, "b": 1, "n": 100,
    })
    assert integrate.status_code == 200
    data = integrate.get_json()["data"]
    assert data["trapezoidal"] == pytest.approx(1 / 3, rel=1e-4)
    assert data["simpson"] == pytest.approx(1 / 3, rel=1e-6)

    differentiate = client.post("/api/numerical/differentiate", json={
        "expr": "x**2", "x": 3, "h": 1e-5, "method": "central",
    })
    assert differentiate.status_code == 200
    data = differentiate.get_json()["data"]
    assert data["approx"] == pytest.approx(6.0, rel=1e-6)
    assert data["error"] == pytest.approx(0.0, abs=1e-8)

    interpolation = client.post("/api/numerical/interpolate", json={
        "points": "0 0\n1 1\n2 4", "x_eval": 3,
    })
    assert interpolation.status_code == 200
    assert interpolation.get_json()["data"]["value"] == pytest.approx(9.0, rel=1e-6)

    ode = client.post("/api/numerical/ode", json={
        "expr": "x + y", "x0": 0, "y0": 1, "x_end": 1, "h": 0.1, "method": "rk4",
    })
    assert ode.status_code == 200
    data = ode.get_json()["data"]
    assert data["count"] == 11
    assert data["points"][-1]["y"] == pytest.approx(3.4365, rel=1e-3)


def test_api_validation_errors(client):
    bad_expression = client.post("/api/calculus/derivative", json={"expr": "x +"})
    assert bad_expression.status_code == 400
    assert bad_expression.get_json()["ok"] is False

    missing_fields = client.post("/api/matrix/system", json={"a": "1 2\n3 4"})
    assert missing_fields.status_code == 400
    assert missing_fields.get_json()["ok"] is False

    bad_shape = client.post("/api/geometry/planimetry", json={"shape": "hexagon"})
    assert bad_shape.status_code == 400
    assert bad_shape.get_json()["ok"] is False


def test_translation_keys_are_complete():
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    template_keys = set()
    for path in glob.glob(os.path.join(root, "templates", "**", "*.html"), recursive=True):
        with open(path, encoding="utf-8") as handle:
                            template_keys.update(
                    re.findall(r'data-i18n(?:-placeholder|-title|-aria-label)?="([^"]+)"', handle.read())
                )

    # Some templates pass a Jinja variable (``data-i18n="{{ key }}"``); those
    # literal keys are rendered server-side from trusted data and are not
    # template keys, so the static scan must not treat the expression itself
    # as a missing translation.
    template_keys = {key for key in template_keys if "{{" not in key and "{%" not in key}


    js_keys = set()
    for path in glob.glob(os.path.join(root, "static", "js", "**", "*.js"), recursive=True):
        with open(path, encoding="utf-8") as handle:
            js_keys.update(re.findall(r"\bt\(['\"]([^'\"]+)['\"]", handle.read()))

    used = template_keys | js_keys
    translations = {}
    for lang in ("ru", "en", "uz"):
        with open(os.path.join(root, "static", "translations", f"{lang}.json"), encoding="utf-8") as handle:
            translations[lang] = json.load(handle)

    for lang, data in translations.items():
        assert not (used - set(data)), f"{lang} is missing: {sorted(used - set(data))}"
        assert all(isinstance(value, str) and value.strip() for value in data.values())

    assert set(translations["ru"]) == set(translations["en"]) == set(translations["uz"])


# ---------------------------------------------------------------------------
# Personal cabinet: profile editing, email and Telegram linking
# ---------------------------------------------------------------------------

@pytest.fixture()
def account_client():
    app = create_app()
    # The account blueprint validates CSRF itself, so the switch below only
    # affects the global hook, not what this module asserts.
    app.config.update(
        TESTING=True, ACCOUNT_SHOW_DEV_CODES=True, CSRF_ENABLED=False
    )
    with app.test_client() as test_client:
        yield test_client


def _delete_user_by_phone(phone):
    user = User.get_by_phone(phone)
    if user:
        User.delete(user.id)


def _register_and_login(client, phone, password):
    _delete_user_by_phone(phone)
    response = client.post(
        "/auth/register",
        data={
            "first_name": "Тест",
            "last_name": "Кабинет",
            "patronymic": "Проверка",
            "phone": phone,
            "password": password,
            "password2": password,
        },
    )
    assert response.status_code == 302
    response = client.post("/auth/login", data={"phone": phone, "password": password})
    assert response.status_code == 302
    return User.get_by_phone(phone)


def _csrf_token(client):
    response = client.get("/settings")
    assert response.status_code == 200
    match = re.search(r'name="csrf_token" value="([^"]+)"', response.get_data(as_text=True))
    assert match, "CSRF token is missing from the settings page"
    return match.group(1)


def test_account_profile_update_and_password_change(account_client):
    phone = "+998 99 555 01 01"
    password = "StartPass123!"
    new_password = "NewPass456!"
    try:
        _register_and_login(account_client, phone, password)
        token = _csrf_token(account_client)

        response = account_client.post(
            "/account/profile",
            data={
                "csrf_token": token,
                "first_name": "Обновлённый",
                "last_name": "Профиль",
                "patronymic": "Тестович",
                "phone": phone,
                "city": "Ташкент",
                "birth_date": "1990-05-17",
                "bio": "Люблю математику и Quantix.",
            },
        )
        assert response.status_code == 302
        assert response.headers["Location"].endswith("#account-profile")

        user = User.get_by_phone(phone)
        assert user.first_name == "Обновлённый"
        assert user.last_name == "Профиль"
        assert user.city == "Ташкент"
        assert user.birth_date == "1990-05-17"
        assert user.bio == "Люблю математику и Quantix."

        profile_html = account_client.get("/auth/profile").get_data(as_text=True)
        assert "Обновлённый" in profile_html
        assert "Ташкент" in profile_html
        assert "Люблю математику и Quantix." in profile_html

        response = account_client.post(
            "/account/password",
            data={
                "csrf_token": token,
                "current_password": password,
                "new_password": new_password,
                "confirm_password": new_password,
            },
        )
        assert response.status_code == 302
        assert response.headers["Location"].endswith("#account-security")

        account_client.get("/auth/logout")
        old_login = account_client.post(
            "/auth/login", data={"phone": phone, "password": password}
        )
        assert old_login.status_code == 200
        new_login = account_client.post(
            "/auth/login", data={"phone": phone, "password": new_password}
        )
        assert new_login.status_code == 302
    finally:
        _delete_user_by_phone(phone)


def test_email_linking_flow(account_client):
    phone = "+998 99 555 01 02"
    email = f"quantix.{uuid.uuid4().hex[:10]}@example.com"
    try:
        _register_and_login(account_client, phone, "StartPass123!")
        token = _csrf_token(account_client)

        response = account_client.post(
            "/account/email/request",
            data={"csrf_token": token, "email": email},
            follow_redirects=True,
        )
        assert response.status_code == 200
        html = response.get_data(as_text=True)
        code_match = re.search(r'account-code__value">(\d{6})<', html)
        assert code_match, "The development email code is not rendered"
        code = code_match.group(1)

        wrong_code = "000000" if code != "000000" else "111111"
        response = account_client.post(
            "/account/email/verify",
            data={"csrf_token": token, "code": wrong_code},
            follow_redirects=True,
        )
        assert "Неверный или истёкший код" in response.get_data(as_text=True)

        response = account_client.post(
            "/account/email/verify",
            data={"csrf_token": token, "code": code},
            follow_redirects=True,
        )
        assert "Email успешно подтверждён" in response.get_data(as_text=True)

        user = User.get_by_phone(phone)
        assert user.email == email
        assert user.email_verified_at
        profile_html = account_client.get("/auth/profile").get_data(as_text=True)
        assert "Email привязан" in profile_html

        response = account_client.post(
            "/account/email/unlink",
            data={"csrf_token": token},
            follow_redirects=True,
        )
        assert response.status_code == 200
        user = User.get_by_phone(phone)
        assert user.email is None
        assert user.email_verified_at is None
    finally:
        _delete_user_by_phone(phone)


def test_telegram_linking_flow(account_client):
    phone = "+998 99 555 01 03"
    chat_id = 987654322
    try:
        _register_and_login(account_client, phone, "StartPass123!")
        token = _csrf_token(account_client)

        response = account_client.post(
            "/account/telegram/link",
            data={"csrf_token": token},
            follow_redirects=True,
        )
        assert response.status_code == 200
        code_match = re.search(
            r'account-code__value">([A-Z2-9]{8})<', response.get_data(as_text=True)
        )
        assert code_match, "The Telegram link code is not rendered"
        code = code_match.group(1)

        webhook = account_client.post(
            "/api/telegram/webhook",
            json={
                "update_id": 1,
                "message": {
                    "message_id": 1,
                    "text": "/start " + code,
                    "chat": {"id": chat_id, "type": "private"},
                    "from": {"id": chat_id, "username": "quantix_tester"},
                },
            },
        )
        assert webhook.status_code == 200
        assert webhook.get_json()["ok"] is True

        user = User.get_by_phone(phone)
        assert user.telegram_chat_id == str(chat_id)
        assert user.telegram_username == "quantix_tester"

        status = account_client.get("/account/telegram/status")
        assert status.status_code == 200
        assert status.get_json()["data"]["linked"] is True
        profile_html = account_client.get("/auth/profile").get_data(as_text=True)
        assert "Telegram привязан" in profile_html

        response = account_client.post(
            "/account/telegram/unlink",
            data={"csrf_token": token},
            follow_redirects=True,
        )
        assert response.status_code == 200
        user = User.get_by_phone(phone)
        assert user.telegram_chat_id is None
        assert user.telegram_username is None
    finally:
        _delete_user_by_phone(phone)


def test_account_csrf_and_validation(account_client):
    phone = "+998 99 555 01 04"
    try:
        _register_and_login(account_client, phone, "StartPass123!")

        rejected = account_client.post(
            "/account/profile",
            data={
                "first_name": "Без",
                "last_name": "Токена",
                "phone": phone,
            },
        )
        assert rejected.status_code == 400

        token = _csrf_token(account_client)
        invalid = account_client.post(
            "/account/profile",
            data={
                "csrf_token": token,
                "first_name": "Плохой",
                "last_name": "Номер",
                "phone": "12345",
            },
            follow_redirects=True,
        )
        assert invalid.status_code == 200
        assert "Укажите номер в формате" in invalid.get_data(as_text=True)

        user = User.get_by_phone(phone)
        assert user.phone == phone
        assert user.first_name == "Тест"

        invalid_email = account_client.post(
            "/account/email/request",
            data={"csrf_token": token, "email": "not-an-email"},
            follow_redirects=True,
        )
        assert "Введите корректный email" in invalid_email.get_data(as_text=True)
    finally:
        _delete_user_by_phone(phone)
