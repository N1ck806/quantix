

def _login(client, user_id=1):
    with client.session_transaction() as s:
        s['user_id'] = user_id


def test_learning_index(client):
    _login(client)
    assert client.get('/learning/').status_code == 200


def test_bookmarks(client):
    _login(client)
    assert client.get('/bookmarks/').status_code == 200


def test_search(client):
    _login(client)
    assert client.get('/search?q=test').status_code == 200


def test_daily(client):
    _login(client)
    r = client.get('/daily', follow_redirects=True)
    assert r.status_code == 200


def test_achievements(client):
    _login(client)
    assert client.get('/achievements').status_code == 200


def test_leaderboard(client):
    _login(client)
    assert client.get('/leaderboard').status_code == 200


def test_srs(client):
    _login(client)
    assert client.get('/srs').status_code == 200


def test_lab3d(client):
    assert client.get('/lab3d').status_code == 200


def test_forum(client):
    _login(client)
    assert client.get('/forum/').status_code == 200


def test_view_history(client):
    _login(client)
    assert client.get('/history/views').status_code == 200


def test_2fa_setup(client):
    _login(client)
    assert client.get('/auth/2fa/setup').status_code == 200


def test_linalg3d_api(client):
    r = client.post('/api/linalg3d/transform', json={'matrix': [[1,0,0],[0,1,0],[0,0,1]]})
    assert r.status_code == 200
    assert r.get_json()['ok'] is True


def test_admin_analytics(client):
    _login(client, 3)
    assert client.get('/admin/analytics').status_code == 200


def test_admin_audit(client):
    _login(client, 3)
    assert client.get('/admin/audit').status_code == 200


def test_forum_index(client):
    _login(client)
    assert client.get('/forum/').status_code == 200


def test_forum_create_topic(client):
    _login(client)
    r = client.post('/forum/topic/create', data={'csrf_token':'x','title':'Test topic','body':'Body text'})
    assert r.status_code in (200, 302)


def test_view_history_clear(client):
    _login(client)
    r = client.post('/history/views/clear')
    assert r.status_code in (200, 302)

