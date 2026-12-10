p = 'templates/admin/users.html'
s = open(p, encoding='utf-8').read()
old = """                <td>
                  <form method="post" action="{{ url_for('admin.set_role', user_id=u.id) }}" class="admin-inline">
                    <select name="role">
                      {% for r in roles %}
                      <option value="{{ r }}" {% if u.role == r %}selected{% endif %}>{{ r }}</option>
                      {% endfor %}
                    </select>
                    <button type="submit" class="btn btn-ghost btn-sm" data-i18n="admin.apply">Применить</button>
                  </form>
                </td>"""
new = """                <td>
                  <form method="post" action="{{ url_for('admin.set_role', user_id=u.id) }}" class="admin-inline admin-role-form">
                    <div class="admin-role-selector">
                      <div class="admin-role-selector__icon role-{{ u.role }}">{{ u.role[0] | upper }}</div>
                      <select name="role" class="admin-role-select">
                        {% for r in roles %}
                        <option value="{{ r }}" {% if u.role == r %}selected{% endif %}>{{ r }}</option>
                        {% endfor %}
                      </select>
                      <svg class="admin-role-selector__chev" viewBox="0 0 12 12" width="12" height="12"><path d="M2 4l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>
                    </div>
                    <button type="submit" class="btn btn-primary btn-sm admin-role-apply" data-i18n="admin.apply">Применить</button>
                  </form>
                </td>"""
assert old in s, 'pattern not found'
s = s.replace(old, new)
open(p, 'w', encoding='utf-8').write(s)
print('done')
