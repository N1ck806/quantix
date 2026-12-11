"""Official PDF export for the Quantix platform.

The report is drawn directly with ReportLab so it stays self-contained: no
browser, no headless engine, no external assets beyond the fonts bundled in
``static/fonts`` (DejaVu Sans covers Cyrillic).

The document has an official cover with the platform emblem and the signed-in
profile, a few content pages describing the platform, and a closing thank-you
page. Every page carries the brand line and its page number.
"""
from __future__ import annotations

import io
import os
from datetime import datetime

from reportlab.lib.colors import Color, HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

PAGE_W, PAGE_H = A4

# Brand palette (print-safe, slightly deeper than the on-screen neon accents).
INK = HexColor("#101826")
MUTED = HexColor("#5B6779")
SOFT = HexColor("#F2F7F9")
LINE = HexColor("#D7E1E8")
ACCENT = HexColor("#0E9F92")
ACCENT_DARK = HexColor("#0A7C72")
VIOLET = HexColor("#6553D6")
WARN = HexColor("#C98A2E")
WHITE = Color(1, 1, 1)

FONT = "QuantixSans"
FONT_BOLD = "QuantixSans-Bold"
FONT_ITALIC = "QuantixSans-Italic"

BRAND = "QUANTIX"
TAGLINE = "МАТЕМАТИЧЕСКАЯ ПЛАТФОРМА"
DOC_TITLE = "Официальный обзор платформы"

ROLE_LABELS = {
    "student": "Студент",
    "teacher": "Преподаватель",
    "admin": "Администратор",
    "coder": "Разработчик",
    "tutor": "Наставник",
}

MONTHS = {
    1: "января", 2: "февраля", 3: "марта", 4: "апреля", 5: "мая",
    6: "июня", 7: "июля", 8: "августа", 9: "сентября", 10: "октября",
    11: "ноября", 12: "декабря",
}

FEATURES = [
    ("01", "Точные вычисления",
     "Матрицы, производные, интегралы, регрессия и вероятность. Дроби остаются дробями, шаги решения сохраняются."),
    ("02", "Интерактивные графики",
     "Функции, поверхности z = f(x, y), линейные преобразования и Монте-Карло в реальном времени."),
    ("03", "Библиотека теории",
     "Объяснения «с нуля», ключевые понятия, формулы и справочник обозначений с разобранными примерами."),
    ("04", "Обучение и тесты",
     "Статические и генерируемые тесты, материалы, группы, сертификация и история прогресса."),
    ("05", "Ежедневная практика",
     "Ежедневные задачи, серия дней (streak), достижения, лидерборд и SRS-карточки для повторения."),
    ("06", "Персонализация",
     "Темы, акцентные цвета, фон, радиусы, шрифты и анимации — настройки применяются ко всем страницам."),
]

WORKFLOW = [
    ("01", "Изучите теорию", "Откройте библиотеку: объяснение, понятия и формулы по выбранной теме."),
    ("02", "Посчитайте", "Перейдите в лабораторию и введите данные — получите точный результат."),
    ("03", "Визуализируйте", "Графики и 3D-сцены покажут, что стоит за числами."),
    ("04", "Закрепите", "Тесты, SRS-карточки и ежедневные задачи помогут запомнить."),
]

TOOL_GROUPS = [
    ("Линейная алгебра", "Матрицы · определитель · обратная · ранг · СЛАУ · собственные значения · LU · обусловленность"),
    ("Анализ", "Производная · интеграл · предел · исследование функции · графики"),
    ("Геометрия", "Векторы · расстояния · площади · объёмы · аналитическая геометрия"),
    ("Вероятность", "Комбинаторика · биномиальное · нормальное · статистика · Байес · симуляция"),
    ("Численные методы", "Бисекция · Ньютон · интегрирование · интерполяция · ОДУ · корни полиномов"),
    ("Символьные и продвинутые", "Символьные матрицы · комплексные числа · теория чисел · полиномы"),
]


# ---------------------------------------------------------------------------
# Fonts
# ---------------------------------------------------------------------------

_REGISTERED = False


def _font_dir():
    return os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__)))), "static", "fonts")


def _ensure_fonts():
    global _REGISTERED
    if _REGISTERED:
        return
    folder = _font_dir()
    pdfmetrics.registerFont(TTFont(FONT, os.path.join(folder, "DejaVuSans.ttf")))
    pdfmetrics.registerFont(TTFont(FONT_BOLD, os.path.join(folder, "DejaVuSans-Bold.ttf")))
    pdfmetrics.registerFont(TTFont(FONT_ITALIC, os.path.join(folder, "DejaVuSans-Oblique.ttf")))
    pdfmetrics.registerFontFamily(FONT, normal=FONT, bold=FONT_BOLD, italic=FONT_ITALIC)
    _REGISTERED = True


# ---------------------------------------------------------------------------
# Text helpers
# ---------------------------------------------------------------------------

def _width(text, font, size, char_space=0.0):
    return pdfmetrics.stringWidth(text, font, size) + char_space * max(0, len(text) - 1)


def _wrap(text, font, size, max_width):
    lines = []
    for paragraph in str(text or "").split("\n"):
        words = paragraph.split()
        current = ""
        for word in words:
            candidate = (current + " " + word).strip()
            if _width(candidate, font, size) <= max_width or not current:
                current = candidate
            else:
                lines.append(current)
                current = word
        lines.append(current)
    return lines


def _draw_wrapped(c, text, x, y, max_width, font=FONT, size=9.2, leading=13.4,
                  color=MUTED, limit=None):
    lines = _wrap(text, font, size, max_width)
    if limit:
        lines = lines[:limit]
    c.setFont(font, size)
    c.setFillColor(color)
    for index, line in enumerate(lines):
        c.drawString(x, y - index * leading, line)
    return y - len(lines) * leading


def _draw_tracked(c, text, x, y, font, size, color, track=2.0):
    c.setFont(font, size)
    c.setFillColor(color)
    c.drawString(x, y, text, charSpace=track)


def _centered_tracked(c, text, y, font, size, color, track=2.0):
    width = _width(text, font, size, track)
    _draw_tracked(c, text, (PAGE_W - width) / 2, y, font, size, color, track)


# ---------------------------------------------------------------------------
# Brand marks
# ---------------------------------------------------------------------------

def _hex_points(cx, cy, radius):
    import math
    points = []
    for step in range(6):
        angle = math.radians(60 * step - 30)
        points.append((cx + radius * math.cos(angle), cy + radius * math.sin(angle)))
    return points


def _draw_emblem(c, cx, cy, radius, accent=ACCENT, ink=INK):
    """Hexagonal Quantix emblem with a stylised Q inside."""
    path = c.beginPath()
    points = _hex_points(cx, cy, radius)
    path.moveTo(*points[0])
    for point in points[1:]:
        path.lineTo(*point)
    path.close()

    c.saveState()
    c.setFillColor(Color(accent.red, accent.green, accent.blue, alpha=0.10))
    c.setStrokeColor(accent)
    c.setLineWidth(max(1.2, radius * 0.055))
    c.drawPath(path, stroke=1, fill=1)

    # Q: a ring with a tail, drawn as vector strokes so it stays crisp.
    c.setStrokeColor(ink)
    c.setLineWidth(max(1.6, radius * 0.085))
    c.circle(cx, cy + radius * 0.06, radius * 0.40, stroke=1, fill=0)
    tail = c.beginPath()
    tail.moveTo(cx + radius * 0.18, cy - radius * 0.20)
    tail.lineTo(cx + radius * 0.46, cy - radius * 0.50)
    c.setStrokeColor(accent)
    c.setLineCap(1)
    c.drawPath(tail, stroke=1, fill=0)

    # Small orbit dot for the "quantum" cue.
    c.setFillColor(accent)
    c.circle(cx + radius * 0.46, cy + radius * 0.44, max(1.4, radius * 0.075), stroke=0, fill=1)
    c.restoreState()


def _draw_brand_lockup(c, cx, y, size=1.0):
    _draw_emblem(c, cx, y, 26 * size)
    _centered_tracked(c, BRAND, y - 40 * size, FONT_BOLD, 19 * size, INK, 5 * size)


# ---------------------------------------------------------------------------
# Page chrome
# ---------------------------------------------------------------------------

def _draw_frame(c, inset=24):
    c.saveState()
    c.setStrokeColor(ACCENT)
    c.setLineWidth(1.1)
    c.rect(inset, inset, PAGE_W - inset * 2, PAGE_H - inset * 2)
    c.setStrokeColor(LINE)
    c.setLineWidth(0.6)
    c.rect(inset + 6, inset + 6, PAGE_W - (inset + 6) * 2, PAGE_H - (inset + 6) * 2)
    # Corner ticks give the cover an official, engraved feel.
    c.setStrokeColor(ACCENT)
    c.setLineWidth(1.4)
    for x, y in ((inset, inset), (PAGE_W - inset, inset),
                 (inset, PAGE_H - inset), (PAGE_W - inset, PAGE_H - inset)):
        c.line(x - 5, y, x + 5, y)
        c.line(x, y - 5, x, y + 5)
    c.restoreState()


def _draw_header(c, section_no):
    c.saveState()
    _draw_emblem(c, 60, PAGE_H - 54, 12)
    _draw_tracked(c, BRAND, 80, PAGE_H - 58, FONT_BOLD, 10.5, INK, 2.4)
    c.setFont(FONT, 7.6)
    c.setFillColor(MUTED)
    c.drawRightString(PAGE_W - 52, PAGE_H - 58, DOC_TITLE.upper())
    c.setStrokeColor(LINE)
    c.setLineWidth(0.7)
    c.line(52, PAGE_H - 74, PAGE_W - 52, PAGE_H - 74)
    c.restoreState()


def _draw_footer(c, page_no, total_pages, meta):
    c.saveState()
    c.setStrokeColor(LINE)
    c.setLineWidth(0.7)
    c.line(52, 62, PAGE_W - 52, 62)
    c.setFont(FONT, 7.4)
    c.setFillColor(MUTED)
    c.drawString(52, 48, "QUANTIX · математическая платформа")
    c.drawCentredString(PAGE_W / 2, 48, "Документ № %s · %s" % (meta["doc_no"], meta["date_short"]))
    c.setFont(FONT_BOLD, 7.8)
    c.setFillColor(ACCENT_DARK)
    c.drawRightString(PAGE_W - 52, 48, "Стр. %d / %d" % (page_no, total_pages))
    c.restoreState()


def _section_title(c, number, title, subtitle=None):
    y = PAGE_H - 116
    c.setFont(FONT_BOLD, 8)
    c.setFillColor(ACCENT)
    c.drawString(52, y, number)
    c.setFont(FONT_BOLD, 20)
    c.setFillColor(INK)
    c.drawString(52 + 34, y - 2, title)
    c.setStrokeColor(LINE)
    c.setLineWidth(0.8)
    c.line(52, y - 16, PAGE_W - 52, y - 16)
    if subtitle:
        _draw_wrapped(c, subtitle, 52, y - 34, PAGE_W - 104, size=9.6, leading=14, limit=3)
        return y - 78
    return y - 34


def _card(c, x, y, w, h, fill=WHITE, stroke=LINE, radius=7):
    c.setFillColor(fill)
    c.setStrokeColor(stroke)
    c.setLineWidth(0.8)
    c.roundRect(x, y, w, h, radius, stroke=1, fill=1)


# ---------------------------------------------------------------------------
# Avatar
# ---------------------------------------------------------------------------

def _avatar_reader(avatar_url):
    if not avatar_url:
        return None
    url = str(avatar_url)
    if url.startswith("/account/avatar_file/"):
        try:
            import io as _io
            from app.db import connect as _db_connect
            uid = int(url.rsplit("/", 1)[1].split("?")[0])
            conn = _db_connect()
            try:
                row = conn.execute("SELECT data FROM user_avatars WHERE user_id=?", (uid,)).fetchone()
            finally:
                conn.close()
            if row and row[0]:
                return ImageReader(_io.BytesIO(bytes(row[0])))
        except Exception:
            return None
        return None
    relative = url.split("?", 1)[0].lstrip("/")
    if not relative.startswith("static/"):
        return None
    static_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    path = os.path.normpath(os.path.join(static_root, relative))
    if not path.startswith(os.path.normpath(static_root)):
        return None
    if not os.path.isfile(path):
        return None
    try:
        return ImageReader(path)
    except Exception:
        return None


def _draw_avatar(c, cx, cy, radius, profile):
    c.saveState()
    c.setFillColor(SOFT)
    c.setStrokeColor(ACCENT)
    c.setLineWidth(1.6)
    c.circle(cx, cy, radius, stroke=1, fill=1)

    reader = _avatar_reader(profile.get("avatar"))
    if reader is not None:
        clip = c.beginPath()
        clip.circle(cx, cy, radius - 1.6)
        c.clipPath(clip, stroke=0, fill=0)
        c.drawImage(reader, cx - radius, cy - radius, radius * 2, radius * 2,
                    preserveAspectRatio=True, anchor="c", mask="auto")
    else:
        c.setFont(FONT_BOLD, radius * 0.62)
        c.setFillColor(ACCENT_DARK)
        c.drawCentredString(cx, cy - radius * 0.22, profile.get("initials") or "QX")
    c.restoreState()


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------

def _draw_cover(c, profile, meta, learning=None):
    _draw_frame(c)

    _draw_emblem(c, PAGE_W / 2, PAGE_H - 170, 52)
    _centered_tracked(c, BRAND, PAGE_H - 262, FONT_BOLD, 36, INK, 9)
    _centered_tracked(c, TAGLINE, PAGE_H - 288, FONT, 9, ACCENT_DARK, 3.2)

    c.setStrokeColor(LINE)
    c.setLineWidth(0.8)
    c.line(PAGE_W / 2 - 44, PAGE_H - 310, PAGE_W / 2 + 44, PAGE_H - 310)
    c.setFillColor(ACCENT)
    c.circle(PAGE_W / 2, PAGE_H - 310, 2.2, stroke=0, fill=1)

    _centered_tracked(c, "ОФИЦИАЛЬНЫЙ ОБЗОР ПЛАТФОРМЫ", PAGE_H - 344, FONT_BOLD, 10.5, INK, 2.6)
    c.setFont(FONT, 8.6)
    c.setFillColor(MUTED)
    c.drawCentredString(PAGE_W / 2, PAGE_H - 362,
                        "Теория, вычисления и визуализация в одной математической среде")

    # Profile card -----------------------------------------------------
    card_x, card_y, card_w, card_h = 74, 300, PAGE_W - 148, 150
    _card(c, card_x, card_y, card_w, card_h, fill=HexColor("#FBFDFE"))
    c.setFillColor(ACCENT)
    c.rect(card_x, card_y, 4, card_h, stroke=0, fill=1)

    _draw_avatar(c, card_x + 74, card_y + card_h / 2 + 4, 38, profile)
    c.setFont(FONT_BOLD, 7)
    c.setFillColor(ACCENT_DARK)
    c.drawString(card_x + 54, card_y + card_h - 24, "ВЛАДЕЛЕЦ ДОКУМЕНТА")

    text_x = card_x + 134
    c.setFont(FONT_BOLD, 15.5)
    c.setFillColor(INK)
    c.drawString(text_x, card_y + card_h - 44, profile["name"])

    c.setFont(FONT, 9.2)
    c.setFillColor(MUTED)
    c.drawString(text_x, card_y + card_h - 62, profile["role"])

    c.setStrokeColor(LINE)
    c.setLineWidth(0.6)
    c.line(text_x, card_y + card_h - 72, card_x + card_w - 22, card_y + card_h - 72)

    details = [
        ("Контакт", profile["contact"]),
        ("В системе с", profile["member_since"]),
        ("Идентификатор", profile["account_id"]),
        ("Освоение", "%d%%" % int((learning or {}).get("overall", 0))),
    ]
    for index, (label, value) in enumerate(details):
        row_y = card_y + card_h - 90 - index * 16
        c.setFont(FONT, 8)
        c.setFillColor(MUTED)
        c.drawString(text_x, row_y, label)
        c.setFont(FONT_BOLD, 8.6)
        c.setFillColor(INK)
        c.drawString(text_x + 92, row_y, str(value))

    if profile.get("is_guest"):  # pragma: no cover - route requires a signed-in user
        c.setFont(FONT_ITALIC, 7.4)
        c.setFillColor(WARN)
        c.drawRightString(card_x + card_w - 22, card_y + 12,
                          "Профиль не подтверждён: документ сформирован для гостя")

    # Document facts ---------------------------------------------------
    facts_y = 246
    columns = [
        ("ДАТА ФОРМИРОВАНИЯ", meta["date_long"]),
        ("НОМЕР ДОКУМЕНТА", meta["doc_no"]),
        ("ВЕРСИЯ", "2026.11 · офлайн"),
    ]
    col_width = (PAGE_W - 148) / 3
    for index, (label, value) in enumerate(columns):
        x = 74 + index * col_width
        c.setFont(FONT_BOLD, 7)
        c.setFillColor(ACCENT_DARK)
        c.drawString(x, facts_y, label)
        c.setFont(FONT, 9)
        c.setFillColor(INK)
        c.drawString(x, facts_y - 14, value)
    c.setStrokeColor(LINE)
    c.line(74, 200, PAGE_W - 74, 200)

    c.setFont(FONT, 7.6)
    c.setFillColor(MUTED)
    c.drawCentredString(PAGE_W / 2, 182,
                        "Документ сформирован автоматически платформой Quantix и не требует подписи.")
    _centered_tracked(c, "QUANTIX · LOCAL MATH PLATFORM", 90, FONT_BOLD, 7.6, MUTED, 2.4)


def _draw_about(c, profile, meta):
    _draw_header(c, "01")
    y = _section_title(c, "01", "О платформе",
                       "Quantix — локальная математическая платформа: библиотека теории, "
                       "лаборатория точных вычислений и интерактивные визуализации в одном интерфейсе.")
    y = _draw_wrapped(
        c,
        "Платформа объединяет три привычных инструмента — учебник, калькулятор и среду "
        "визуализации. Каждый раздел библиотеки объясняет идею «с нуля», показывает разобранный "
        "пример и ведёт к инструменту, который считает те же величины на ваших данных. "
        "Вычисления выполняются на сервере с точной арифметикой: дроби остаются дробями, "
        "а шаги решения можно проверить.",
        52, y, PAGE_W - 104, size=9.4, leading=14.4, limit=8,
    )
    y -= 22

    c.setFont(FONT_BOLD, 10)
    c.setFillColor(INK)
    c.drawString(52, y, "Ключевые возможности")
    y -= 16
    box_w = (PAGE_W - 104 - 14) / 2
    box_h = 78
    for index, (number, title, text) in enumerate(FEATURES):
        col = index % 2
        row = index // 2
        x = 52 + col * (box_w + 14)
        box_y = y - box_h - row * (box_h + 12)
        _card(c, x, box_y, box_w, box_h, fill=HexColor("#FBFDFE"))
        c.setFont(FONT_BOLD, 8)
        c.setFillColor(ACCENT)
        c.drawString(x + 14, box_y + box_h - 20, number)
        c.setFont(FONT_BOLD, 10)
        c.setFillColor(INK)
        c.drawString(x + 36, box_y + box_h - 20, title)
        _draw_wrapped(c, text, x + 14, box_y + box_h - 38, box_w - 28,
                      size=8.2, leading=12.2, limit=3)

    # Place the metric strip below the third row of feature boxes.
    strip_y = y - (box_h * 3 + 24) - 12 - 58
    _draw_metrics(c, strip_y)


def _draw_audience(c, audience_y):
    c.setFont(FONT_BOLD, 9.6)
    c.setFillColor(INK)
    c.drawString(52, audience_y, "Для кого Quantix")
    audience_y -= 22
    cards = [
        ("Ученики и студенты", "Проверка решений, графики, подготовка к экзаменам."),
        ("Преподаватели", "Тесты, группы, материалы и отслеживание прогресса."),
        ("Исследователи", "Численные методы, регрессия и статистика."),
        ("Самоучки", "Теория, примеры, ежедневные задачи и SRS."),
    ]
    mini_w = (PAGE_W - 104 - 3 * 10) / 4
    for index, (title, text) in enumerate(cards):
        x = 52 + index * (mini_w + 10)
        _card(c, x, audience_y - 66, mini_w, 66, fill=HexColor("#FBFDFE"))
        c.setFont(FONT_BOLD, 8.4)
        c.setFillColor(ACCENT_DARK)
        c.drawString(x + 10, audience_y - 19, title[:22])
        _draw_wrapped(c, text, x + 10, audience_y - 32, mini_w - 20,
                      size=7.4, leading=10.4, limit=3)


def _draw_metrics(c, y):
    metrics = [("6", "направлений"), ("29", "инструментов"), ("3", "языка"), ("∞", "идей")]
    _card(c, 52, y, PAGE_W - 104, 58, fill=SOFT, stroke=LINE)
    step = (PAGE_W - 104) / 4
    for index, (value, label) in enumerate(metrics):
        cx = 52 + step * index + step / 2
        c.setFont(FONT_BOLD, 17)
        c.setFillColor(ACCENT_DARK)
        c.drawCentredString(cx, y + 28, value)
        c.setFont(FONT, 7.6)
        c.setFillColor(MUTED)
        c.drawCentredString(cx, y + 14, label)
        if index:
            c.setStrokeColor(LINE)
            c.line(52 + step * index, y + 12, 52 + step * index, y + 46)


def _draw_directions(c, sections):
    _draw_header(c, "02")
    y = _section_title(c, "02", "Направления",
                       "Шесть направлений: теория и формулы — в библиотеке, вычисления — в лаборатории.")
    for section in sections:
        title = section["title"]["ru"]
        summary = section["summary"]["ru"]
        symbol = section.get("symbol", "∑")
        row_h = 50
        _card(c, 52, y - row_h, PAGE_W - 104, row_h, fill=HexColor("#FBFDFE"))
        c.setFillColor(SOFT)
        c.setStrokeColor(LINE)
        c.roundRect(66, y - row_h + 11, 34, 28, 5, stroke=1, fill=1)
        c.setFont(FONT_BOLD, 10 if len(symbol) > 1 else 11)
        c.setFillColor(ACCENT_DARK)
        c.drawCentredString(83, y - row_h + 20, symbol[:3])
        c.setFont(FONT_BOLD, 10)
        c.setFillColor(INK)
        c.drawString(112, y - row_h + 28, title)
        _draw_wrapped(c, summary, 112, y - row_h + 16, PAGE_W - 112 - 150,
                      size=8.1, leading=11.2, limit=2)
        counts = "%d примеров · %d формул" % (
            len(section.get("examples") or []), len(section.get("formulas") or []))
        c.setFont(FONT, 7.4)
        c.setFillColor(MUTED)
        c.drawRightString(PAGE_W - 66, y - row_h + 21, counts)
        y -= row_h + 8

    y -= 22
    c.setFont(FONT_BOLD, 9.6)
    c.setFillColor(INK)
    c.drawString(52, y, "Инструменты лаборатории")
    y -= 6
    c.setStrokeColor(LINE)
    c.line(52, y, PAGE_W - 52, y)
    y -= 18
    half = (len(TOOL_GROUPS) + 1) // 2
    for column in range(2):
        cy = y
        for name, tools in TOOL_GROUPS[column * half:(column + 1) * half]:
            if not name:
                continue
            c.setFont(FONT_BOLD, 8.6)
            c.setFillColor(ACCENT_DARK)
            c.drawString(52 + column * ((PAGE_W - 104) / 2 + 10), cy, name)
            cy = _draw_wrapped(c, tools, 52 + column * ((PAGE_W - 104) / 2 + 10),
                               cy - 12, (PAGE_W - 104) / 2 - 14,
                               size=7.8, leading=11, limit=3) - 16


def _draw_progress(c, learning):
    """Персональная страница: реальные темы, задания и тесты пользователя."""
    learning = learning or {}
    _draw_header(c, "03")
    y = _section_title(c, "03", "Мой прогресс",
                       "Персональная сводка на %s: освоение тем, задания и результаты тестов."
                       % learning.get("date_label", ""))

    metrics = [
        ("%d%%" % int(learning.get("overall", 0)), "освоение программы"),
        (str(learning.get("tasks_solved", 0)), "заданий решено"),
        (str(learning.get("streak", 0)), "дней подряд"),
        (str(learning.get("tests_passed", 0)), "тестов сдано"),
    ]
    _card(c, 52, y - 60, PAGE_W - 104, 60, fill=SOFT, stroke=LINE)
    step = (PAGE_W - 104) / 4
    for index, (value, label) in enumerate(metrics):
        cx = 52 + step * index + step / 2
        c.setFont(FONT_BOLD, 16)
        c.setFillColor(ACCENT_DARK)
        c.drawCentredString(cx, y - 30, value)
        c.setFont(FONT, 7.2)
        c.setFillColor(MUTED)
        c.drawCentredString(cx, y - 45, label)
        if index:
            c.setStrokeColor(LINE)
            c.line(52 + step * index, y - 52, 52 + step * index, y - 10)
    y -= 82

    c.setFont(FONT_BOLD, 9.6)
    c.setFillColor(INK)
    c.drawString(52, y, "Освоение тем учебного пути")
    y -= 16
    bar_x = 300.0
    bar_w = PAGE_W - 104 - (bar_x - 52)
    for topic in learning.get("topics", []):
        c.setFont(FONT_BOLD, 8.2)
        c.setFillColor(INK)
        c.drawString(52, y, str(topic.get("title", ""))[:46])
        c.setFont(FONT, 7)
        c.setFillColor(MUTED)
        c.drawString(52, y - 10, "%s · %d/%d верно" % (
            topic.get("level", ""), topic.get("solved", 0), topic.get("attempts", 0)))
        c.setFillColor(HexColor("#E4EBF1"))
        c.roundRect(bar_x, y - 4, bar_w, 6, 3, stroke=0, fill=1)
        pct = max(0, min(100, int(topic.get("mastery", 0))))
        if pct:
            c.setFillColor(ACCENT)
            c.roundRect(bar_x, y - 4, max(4.0, bar_w * pct / 100.0), 6, 3, stroke=0, fill=1)
        c.setFont(FONT_BOLD, 8)
        c.setFillColor(INK)
        c.drawRightString(PAGE_W - 52, y, "%d%%" % pct)
        y -= 25

    y -= 4
    card_w = (PAGE_W - 104 - 12) / 2
    card_h = 74
    _card(c, 52, y - card_h, card_w, card_h, fill=HexColor("#FBFDFE"))
    c.setFont(FONT_BOLD, 8)
    c.setFillColor(ACCENT_DARK)
    c.drawString(68, y - 20, "ПЛАН НА СЕГОДНЯ")
    c.setFont(FONT_BOLD, 14)
    c.setFillColor(INK)
    c.drawString(68, y - 42, "%d / %d" % (learning.get("daily_done", 0), learning.get("daily_total", 0)))
    c.setFont(FONT, 7.4)
    c.setFillColor(MUTED)
    c.drawString(68, y - 56, "заданий выполнено")

    x2 = 52 + card_w + 12
    _card(c, x2, y - card_h, card_w, card_h, fill=HexColor("#FBFDFE"))
    c.setFont(FONT_BOLD, 8)
    c.setFillColor(ACCENT_DARK)
    c.drawString(x2 + 16, y - 20, "СЕРТИФИКАЦИЯ")
    certified = learning.get("certified_at")
    c.setFont(FONT_BOLD, 10.5)
    c.setFillColor(INK if certified else MUTED)
    c.drawString(x2 + 16, y - 40, "Сертификат получен" if certified else "Пока не сертифицирован")
    c.setFont(FONT, 7.4)
    c.setFillColor(MUTED)
    c.drawString(x2 + 16, y - 56,
                 str(certified)[:10] if certified else "Продолжайте темы и тесты")
    y -= card_h + 22

    c.setFont(FONT_BOLD, 9.6)
    c.setFillColor(INK)
    c.drawString(52, y, "Последние тесты")
    y -= 16
    tests = learning.get("tests") or []
    if tests:
        for test in tests:
            c.setFont(FONT, 7.8)
            c.setFillColor(MUTED)
            c.drawString(52, y, str(test.get("title", ""))[:62])
            c.setFont(FONT_BOLD, 7.8)
            c.setFillColor(INK)
            c.drawRightString(PAGE_W - 52, y, "%s/%s · %s" % (
                test.get("score", 0), test.get("max_score", 0),
                _format_date(test.get("finished_at"), long=False)))
            y -= 13
    else:
        c.setFont(FONT_ITALIC, 8)
        c.setFillColor(MUTED)
        c.drawString(52, y, "Тестов пока нет — начните с учебного пути и тренировок.")


def _draw_method(c):
    _draw_header(c, "04")
    y = _section_title(c, "04", "Как устроена работа",
                       "Четыре шага от первого знакомства с темой до закреплённого результата.")
    step_w = (PAGE_W - 104 - 3 * 12) / 4
    for index, (number, title, text) in enumerate(WORKFLOW):
        x = 52 + index * (step_w + 12)
        _card(c, x, y - 108, step_w, 108, fill=HexColor("#FBFDFE"))
        c.setFillColor(ACCENT)
        c.circle(x + 20, y - 26, 9, stroke=0, fill=1)
        c.setFont(FONT_BOLD, 7.6)
        c.setFillColor(WHITE)
        c.drawCentredString(x + 20, y - 28.5, number)
        c.setFont(FONT_BOLD, 9)
        c.setFillColor(INK)
        for line_index, line in enumerate(_wrap(title, FONT_BOLD, 9, step_w - 36)[:2]):
            c.drawString(x + 34, y - 23 - line_index * 10, line)
        _draw_wrapped(c, text, x + 12, y - 54, step_w - 24, size=7.8, leading=11.4, limit=4)
    y -= 140

    c.setFont(FONT_BOLD, 10)
    c.setFillColor(INK)
    c.drawString(52, y, "Библиотека и справочные материалы")
    y -= 14
    _draw_wrapped(
        c,
        "В каждом разделе: блок «С нуля», ключевые понятия, формулы и пошаговые примеры. "
        "Единый справочник собирает тождества, производные, интегралы и ряды, а раздел "
        "обозначений объясняет символы, константы и синтаксис ввода.",
        52, y, PAGE_W - 104, size=9, leading=13.6, limit=4,
    )
    y -= 62

    _card(c, 52, y - 88, PAGE_W - 104, 88, fill=SOFT, stroke=LINE)
    c.setFont(FONT_BOLD, 9)
    c.setFillColor(ACCENT_DARK)
    c.drawString(68, y - 24, "СЕРТИФИКАЦИЯ И ПРОГРЕСС")
    _draw_wrapped(
        c,
        "Тесты, группы и материалы преподавателя ведут к сертификации. История прогресса, "
        "достижения и лидерборд показывают движение по курсу, а SRS-карточки возвращают "
        "к темам в нужный момент.",
        68, y - 40, PAGE_W - 136, size=8.6, leading=12.6, limit=4,
    )

    _draw_audience(c, y - 132)


def _draw_thanks(c, profile, meta):
    _draw_frame(c)
    _draw_emblem(c, PAGE_W / 2, PAGE_H - 250, 62)
    c.setStrokeColor(LINE)
    c.setLineWidth(0.8)
    c.line(PAGE_W / 2 - 56, PAGE_H - 330, PAGE_W / 2 + 56, PAGE_H - 330)

    _centered_tracked(c, "БЛАГОДАРИМ ЗА ДОВЕРИЕ", PAGE_H - 372, FONT_BOLD, 9, ACCENT_DARK, 2.8)
    c.setFont(FONT_BOLD, 25)
    c.setFillColor(INK)
    c.drawCentredString(PAGE_W / 2, PAGE_H - 410, "Спасибо, что пользуетесь")
    c.drawCentredString(PAGE_W / 2, PAGE_H - 440, "Quantix")

    _draw_wrapped(
        c,
        "Мы собрали Quantix для тех, кто любит математику за ясность. Каждая формула здесь "
        "проверяема, каждый шаг решения объясним, а результат можно увидеть, а не только "
        "прочитать. Спасибо, что выбираете наш сервис для учёбы, преподавания и исследований.",
        PAGE_W / 2 - 170, PAGE_H - 486, 340, size=10, leading=15.5,
        color=MUTED, limit=6,
    )

    # Signature block
    sig_y = 250
    c.setStrokeColor(LINE)
    c.line(PAGE_W / 2 - 90, sig_y, PAGE_W / 2 + 90, sig_y)
    c.setFont(FONT_BOLD, 10)
    c.setFillColor(INK)
    c.drawCentredString(PAGE_W / 2, sig_y - 18, "Команда Quantix")
    c.setFont(FONT, 8)
    c.setFillColor(MUTED)
    c.drawCentredString(PAGE_W / 2, sig_y - 32, "математическая платформа · %s" % meta["date_long"])

    if profile.get("name"):
        c.setFont(FONT_ITALIC, 8.4)
        c.setFillColor(MUTED)
        c.drawCentredString(PAGE_W / 2, 178,
                            "Документ подготовлен для: %s" % profile["name"])
    _centered_tracked(c, "QUANTIX · LOCAL MATH PLATFORM", 90, FONT_BOLD, 7.6, MUTED, 2.4)


# ---------------------------------------------------------------------------
# Profile + entry point
# ---------------------------------------------------------------------------

def _format_date(value, long=True):
    if not value:
        return "—"
    text = str(value)
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            parsed = datetime.strptime(text[:19], fmt)
            break
        except ValueError:
            parsed = None
    if parsed is None:
        return text[:10]
    if long:
        return "%d %s %d" % (parsed.day, MONTHS[parsed.month], parsed.year)
    return parsed.strftime("%d.%m.%Y")


def _initials(first, last):
    parts = [str(first or "").strip(), str(last or "").strip()]
    letters = "".join(part[0] for part in parts if part)
    return letters.upper() or "QX"


def _field(user, key, default=None):
    """g.user is a plain dict, tests pass objects — read both."""
    if isinstance(user, dict):
        return user.get(key, default)
    return getattr(user, key, default)


def build_profile(user):
    if user is None:
        return {
            "name": "Гость платформы",
            "role": "Профиль не авторизован",
            "contact": "—",
            "member_since": "—",
            "account_id": "QX-GUEST",
            "avatar": None,
            "initials": "QX",
            "is_guest": True,
        }
    first = _field(user, "first_name", "") or ""
    last = _field(user, "last_name", "") or ""
    patronymic = _field(user, "patronymic", "") or ""
    name = " ".join(part for part in (last, first, patronymic) if part).strip() or "Пользователь Quantix"
    role = ROLE_LABELS.get(str(_field(user, "role", "student")), "Пользователь")
    contact = _field(user, "email", None) or _field(user, "phone", None) or "—"
    return {
        "name": name,
        "role": role,
        "contact": contact,
        "member_since": _format_date(_field(user, "created_at", None)),
        "account_id": "QX-%06d" % int(_field(user, "id", 0) or 0),
        "avatar": _field(user, "avatar", None),
        "initials": _initials(first, last),
        "is_guest": False,
    }


def _render_pages(profile, meta, sections, learning, total_pages):
    """Draw all pages once. ``total_pages = 0`` renders a draft without footers."""
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4, pageCompression=1)
    pdf.setTitle("Quantix — %s" % DOC_TITLE)
    pdf.setAuthor("Quantix")
    pdf.setSubject("Официальный обзор математической платформы Quantix")
    pdf.setCreator("Quantix")

    renderers = [
        lambda: _draw_cover(pdf, profile, meta, learning),
        lambda: _draw_about(pdf, profile, meta),
        lambda: _draw_directions(pdf, sections),
        lambda: _draw_progress(pdf, learning),
        lambda: _draw_method(pdf),
        lambda: _draw_thanks(pdf, profile, meta),
    ]
    for page_no, render in enumerate(renderers, start=1):
        render()
        if total_pages:
            _draw_footer(pdf, page_no, total_pages, meta)
        pdf.showPage()
    pdf.save()
    return buffer.getvalue()


def build_report(user=None, learning=None):
    """Return the full official report as PDF bytes."""
    _ensure_fonts()
    from app.library import SECTIONS

    profile = build_profile(user)
    now = datetime.now()
    meta = {
        "date_long": _format_date(now.strftime("%Y-%m-%d %H:%M:%S")),
        "date_short": now.strftime("%d.%m.%Y"),
        "doc_no": "QX-%s-%04d" % (now.strftime("%Y%m%d"), (int(_field(user, "id", 0) or 0) % 10000)),
    }

    # First pass counts pages; the second pass stamps "Стр. N / M" footers.
    draft = _render_pages(profile, meta, SECTIONS, learning, 0)
    import re
    total_pages = max(1, len(re.findall(rb"/Type\s*/Page[^s]", draft)))
    return _render_pages(profile, meta, SECTIONS, learning, total_pages)
