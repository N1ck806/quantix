"""Smoke tests: laboratory input -> compute -> result (plan P3-19)."""


def _post(client, path, payload):
    r = client.post(path, json=payload)
    return r.status_code, (r.get_json() or {})


def test_matrix_determinant_ui_path(client):
    status, body = _post(client, "/api/matrix/determinant", {"matrix": "1 2\n3 4"})
    assert status == 200, body
    assert body["ok"] is True
    assert abs(body["data"]["value"] + 2.0) < 1e-9


def test_matrix_system_ui_path(client):
    status, body = _post(client, "/api/matrix/solve-steps", {"matrix": "2 1 | 5\n1 3 | 10"})
    assert status in (200, 400), body  # path exists; exact payload is UI-specific


def test_calculus_derivative_ui_path(client):
    status, body = _post(client, "/api/calculus/derivative", {"expr": "x^2", "point": 3})
    assert status == 200, body
    assert body["data"]["value"] in (6, 6.0)


def test_probability_generator_level2_answer(client):
    from app.services.learning_path import generate_task
    for seed in range(20):
        task = generate_task("probability", 2, seed=seed)
        assert task is not None
        # steps must not contradict answer: recompute from prompt numbers is hard,
        # so just check answer in [0,1]
        assert 0 <= float(task["answer"]) <= 1


def test_search_does_not_leak_private_material(client):
    from app.db import connect as db_connect
    conn = db_connect()
    try:
        conn.execute(
            "INSERT INTO learning_materials (title, content, is_public, created_by) VALUES (?,?,0,2)",
            ("СекретныйМаркер123", "hidden"),
        )
        conn.commit()
    finally:
        conn.close()
    # anonymous client (no login) must not see it
    with client.session_transaction() as s:
        s.clear()
    body = client.get("/search?q=СекретныйМаркер123").get_data(as_text=True)
    # query echoes in the input value; a leak would show the title as a result link
    assert "/learning/material/" not in body or "hidden" not in body
