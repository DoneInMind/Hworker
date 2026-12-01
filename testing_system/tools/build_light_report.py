"""Лёгкий отчёт: объекты, реляционная схема БД, хэши и почему это работает."""

from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

OUT_DOCX = "ОТЧЁТ_лёгкий_объекты_БД_хэши.docx"
OUT_PNG = "db_schema.png"

REF = "#9b1c1c"
TEXT = "#222222"
GRAY = "#666666"


# --------------------------------------------------------------------------
# Схема БД
# --------------------------------------------------------------------------

def build_diagram():
    W, H = 1060, 1500
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)

    def font(size, bold=False):
        path = "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf"
        return ImageFont.truetype(path, size)

    d.text((40, 18), "Схема БД: таблицы и колонки", fill="black", font=font(20, bold=True))

    col_x = [40, 540]
    box_w = 480
    box_h = 250
    rows = [60, 340, 620, 900, 1180]

    boxes = []

    def table_box(col, row, title, lines):
        x, y = col_x[col], rows[row]
        boxes.append((x, y, box_w, box_h))
        d.rounded_rectangle([x, y, x + box_w, y + box_h], radius=10, fill="#FAFAFA", outline="#4a4a4a", width=2)
        d.rectangle([x, y, x + box_w, y + 34], fill="#D9E2F3")
        d.text((x + 10, y + 7), title, fill="black", font=font(16, bold=True))
        yy = y + 44
        for text, is_ref in lines:
            d.text((x + 12, yy), text, fill=REF if is_ref else TEXT, font=font(14))
            yy += 19

    table_box(0, 0, "test_package", [
        ("package_tag", False),
        ("reference_hash", False),
        ("validator_hash", False),
        ("settings_hash", False),
        ("ref_tests_hash", False),
        ("negatives_hash", False),
        ("files (Pickle)", False),
        ("settings (Pickle)", False),
    ])
    table_box(1, 0, "package_status", [
        ("ok", False),
        ("errors (Pickle)", False),
        ("warnings (Pickle)", False),
        ("env_hash", False),
    ])
    table_box(0, 1, "parse_report", [
        ("homework_ID", False),
        ("ok", False),
        ("solution_hash", False),
        ("diagnostics (Pickle)", False),
    ])
    table_box(1, 1, "test_status", [
        ("input_hash  → test_case", True),
        ("env_hash", False),
        ("decision_value_hash", False),
        ("expected_value_hash → outcome", True),
        ("status, reason", False),
        ("expected_output (BLOB)", False),
    ])
    table_box(0, 2, "test_case", [
        ("name, source", False),
        ("input (BLOB)", False),
        ("input_hash", False),
        ("claimed_output (BLOB)", False),
        ("has_output", False),
    ])
    table_box(1, 2, "run_result", [
        ("program_hash", False),
        ("input_hash  → test_case", True),
        ("limits_hash, env_hash", False),
        ("value_hash  → outcome", True),
        ("termination, exit_code", False),
        ("cpu, wall, max_rss", False),
        ("stdout (BLOB)", False),
        ("stdout_hash, stdout_size", False),
        ("stderr (BLOB)", False),
        ("stdout_complete", False),
    ])
    table_box(0, 3, "outcome", [
        ("verdict", False),
        ("run_value_hash → run_result", True),
        ("expected_value_hash → test_status", True),
        ("compare_hash", False),
    ])
    table_box(1, 3, "verdict", [
        ("solution_hash → parse_report", True),
        ("input_hash  → test_case", True),
        ("run_value_hash → outcome", True),
        ("expected_value_hash → outcome", True),
        ("package_tag → test_package", True),
        ("run_ID → run_result.ID", True),
    ])
    table_box(0, 4, "test_run", [
        ("kind", False),
        ("package_tag → test_package", True),
        ("pool (Pickle)", False),
        ("solutions (Pickle)", False),
        ("round_digest", False),
        ("complete, env_hash", False),
        ("missing (Pickle)", False),
    ])

    # легенда вместо десятого бокса
    x, y = col_x[1], rows[4]
    d.rounded_rectangle([x, y, x + box_w, y + box_h], radius=10, fill="#FFFFFF", outline="#999999", width=2)
    d.text((x + 12, y + 10), "Легенда", fill="black", font=font(16, bold=True))
    legend = [
        "В каждой таблице есть",
        "  ID (PK), timestamp (PK),",
        "  USER_ID, TASK_ID.",
        "Ниже — только специфичные",
        "колонки.",
        "",
        "Красным — логическая ссылка",
        "на другую таблицу.",
        "Внешних ключей в БД нет:",
        "ссылки проверяет код.",
    ]
    yy = y + 42
    for line in legend:
        d.text((x + 12, yy), line, fill=TEXT, font=font(13))
        yy += 19

    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            x1, y1, w1, h1 = boxes[i]
            x2, y2, w2, h2 = boxes[j]
            if x1 < x2 + w2 and x2 < x1 + w1 and y1 < y2 + h2 and y2 < y1 + h1:
                raise AssertionError(f"boxes overlap: {boxes[i]} {boxes[j]}")

    img.save(OUT_PNG)
    print("saved", OUT_PNG)


OUT_PNG2 = "db_storage.png"


def build_storage_diagram():
    W, H = 1100, 1000
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)

    def font(size, bold=False):
        path = "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf"
        return ImageFont.truetype(path, size)

    boxes = []

    def panel(x, y, w, h, title, rows, header="#D9E2F3"):
        boxes.append((x, y, w, h))
        d.rounded_rectangle([x, y, x + w, y + h], radius=10, fill="#FAFAFA", outline="#4a4a4a", width=2)
        d.rectangle([x, y, x + w, y + 34], fill=header)
        d.text((x + 10, y + 7), title, fill="black", font=font(16, bold=True))
        yy = y + 46
        for cells in rows:
            for cx, text, color in cells:
                d.text((x + cx, yy), text, fill=color, font=font(13))
            yy += 21

    def label_box(x, y, w, h, title, lines):
        boxes.append((x, y, w, h))
        d.rounded_rectangle([x, y, x + w, y + h], radius=10, fill="#F4F6FA", outline="#4a4a4a", width=2)
        d.text((x + 10, y + 7), title, fill="black", font=font(14, bold=True))
        yy = y + 32
        for line in lines:
            d.text((x + 10, yy), line, fill=TEXT, font=font(12))
            yy += 18

    def tree_box(x, y, w, h, text):
        boxes.append((x, y, w, h))
        d.rounded_rectangle([x, y, x + w, y + h], radius=8, fill="#E6F3D8", outline="#4a4a4a", width=2)
        d.text((x + 8, y + 8), text, fill=TEXT, font=font(12))

    def arrow(x1, y1, x2, y2):
        d.line([x1, y1, x2, y2], fill="#333333", width=2)
        import math
        ang = math.atan2(y2 - y1, x2 - x1)
        L, a = 11, 0.42
        d.line([x2, y2, x2 - L * math.cos(ang - a), y2 - L * math.sin(ang - a)], fill="#333333", width=2)
        d.line([x2, y2, x2 - L * math.cos(ang + a), y2 - L * math.sin(ang + a)], fill="#333333", width=2)

    d.text((40, 18), "Таблица verdict: колонки, ключи, индексы", fill="black", font=font(19, bold=True))

    black = TEXT
    red = REF
    panel(40, 60, 500, 300, "verdict", [
        [(12, "ID", black), (240, "VARCHAR", black), (340, "PK", red)],
        [(12, "timestamp", black), (240, "FLOAT", black), (340, "PK", red)],
        [(12, "USER_ID", black), (240, "VARCHAR", black), (340, "", black)],
        [(12, "TASK_ID", black), (240, "VARCHAR", black), (340, "", black)],
        [(12, "solution_hash", black), (240, "VARCHAR", black), (340, "→ parse_report", red)],
        [(12, "input_hash", black), (240, "VARCHAR", black), (340, "→ test_case", red)],
        [(12, "run_value_hash", black), (240, "VARCHAR", black), (340, "→ outcome", red)],
        [(12, "expected_value_hash", black), (240, "VARCHAR", black), (340, "→ outcome", red)],
        [(12, "package_tag", black), (240, "VARCHAR", black), (340, "→ test_package", red)],
        [(12, "run_ID", black), (240, "VARCHAR", black), (340, "→ run_result.ID", red)],
    ])

    panel(580, 60, 480, 300, "Индексы (отдельные B-tree)", [
        [(12, "PRIMARY KEY", black), (250, "(ID, timestamp)", black)],
        [(12, "ix_verdict_task_user", black), (250, "(TASK_ID, USER_ID)", black)],
        [(12, "ix_verdict_solution_hash", black), (250, "(solution_hash)", black)],
        [(12, "ix_verdict_input_hash", black), (250, "(input_hash)", black)],
        [(12, "ix_verdict_run_value", black), (250, "(run_value_hash)", black)],
        [(12, "ix_verdict_expected", black), (250, "(expected_value_hash)", black)],
        [(12, "ix_verdict_run_id", black), (250, "(run_ID)", black)],
    ])

    d.text((40, 380), "Где это лежит: один файл SQLite", fill="black", font=font(19, bold=True))

    label_box(40, 420, 300, 100, "data.db", ["4 КБ — основной файл", "после checkpoint"])
    label_box(380, 420, 300, 100, "data.db-wal", ["910 КБ — свежие", "страницы (журнал)"])
    label_box(720, 420, 300, 100, "data.db-shm", ["32 КБ — служебный", "индекс WAL"])

    arrow(380, 480, 340, 480)
    d.text((300, 530), "WAL → checkpoint → основной файл", fill=REF, font=font(11, bold=True))

    tree_box(400, 570, 300, 60, "rootpage 55 — verdict")
    tree_box(250, 670, 260, 60, "внутренняя страница")
    tree_box(590, 670, 260, 60, "внутренняя страница")
    tree_box(60, 770, 210, 70, "лист: строки")
    tree_box(300, 770, 210, 70, "лист: строки")
    tree_box(560, 770, 210, 70, "лист: строки")
    tree_box(800, 770, 210, 70, "лист: строки")

    arrow(550, 630, 380, 670)
    arrow(550, 630, 720, 670)
    arrow(380, 730, 165, 770)
    arrow(380, 730, 405, 770)
    arrow(720, 730, 665, 770)
    arrow(720, 730, 905, 770)

    label_box(40, 870, 320, 90, "Что важно", ["Каждая таблица и индекс —", "отдельное B-tree. Листья", "хранят строки / ключи."])
    label_box(380, 870, 320, 90, "Страница", ["4096 байт. BLOB/Pickle", "больше страницы уходит", "в overflow-страницы."])
    label_box(720, 870, 340, 90, "Всего", ["21 таблица — это страницы", "одного .db (+ WAL),", "а не отдельные файлы."])

    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            x1, y1, w1, h1 = boxes[i]
            x2, y2, w2, h2 = boxes[j]
            if x1 < x2 + w2 and x2 < x1 + w1 and y1 < y2 + h2 and y2 < y1 + h1:
                raise AssertionError(f"boxes overlap: {boxes[i]} {boxes[j]}")

    img.save(OUT_PNG2)
    print("saved", OUT_PNG2)


# --------------------------------------------------------------------------
# Word
# --------------------------------------------------------------------------

def set_run_font(run, name="Times New Roman", size=12, bold=None, italic=None, color=None):
    run.font.name = name
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color is not None:
        run.font.color.rgb = RGBColor(*color)


def add_table(document, headers, rows, caption=None, widths=None, font_size=9.5):
    if caption:
        p = document.add_paragraph()
        set_run_font(p.add_run(caption), size=9.5, italic=True, color=(90, 90, 90))
    table = document.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, text in enumerate(headers):
        c = table.rows[0].cells[i]
        c.text = ""
        set_run_font(c.paragraphs[0].add_run(str(text)), size=font_size, bold=True)
        shd = OxmlElement("w:shd")
        shd.set(qn("w:fill"), "D9E2F3")
        c._tc.get_or_add_tcPr().append(shd)
    for row in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row):
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            set_run_font(p.add_run(str(value)), size=font_size)
            p.paragraph_format.space_after = Pt(0)
    if widths:
        for i, w in enumerate(widths):
            for row in table.rows:
                row.cells[i].width = Cm(w)
    document.add_paragraph()


def add_code(document, text):
    for line in text.split("\n"):
        p = document.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.6)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        set_run_font(p.add_run(line if line else " "), name="Consolas", size=9)


def bullet(document, text):
    p = document.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(2)
    set_run_font(p.add_run(text), size=11.5)


def build_docx():
    doc = Document()
    sec = doc.sections[0]
    sec.top_margin = Cm(2.0)
    sec.bottom_margin = Cm(2.0)
    sec.left_margin = Cm(2.2)
    sec.right_margin = Cm(2.0)

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal.paragraph_format.line_spacing = 1.15
    normal.paragraph_format.space_after = Pt(6)

    for name, size in (("Heading 1", 15), ("Heading 2", 13)):
        s = doc.styles[name]
        s.font.name = "Times New Roman"
        s.font.size = Pt(size)
        s.font.bold = True
        s.font.color.rgb = RGBColor(20, 40, 80)
        s.paragraph_format.space_before = Pt(10)
        s.paragraph_format.space_after = Pt(4)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_run_font(p.add_run("Слой данных тестирующей системы hworker"), size=20, bold=True)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_run_font(p.add_run("Объекты, схема БД, хэши"), size=13, italic=True)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_run_font(p.add_run("1 декабря 2026 г."), size=10, color=(100, 100, 100))

    # ------------------------------------------------------------- объекты
    doc.add_heading("1. Объекты", level=1)
    doc.add_paragraph(
        "Все объекты лежат в depot и имеют общий каркас: ID, USER_ID, TASK_ID, timestamp. "
        "Флаг «версионный» означает, что объект хранит историю: один ID, разные timestamp. "
        "Неверсионный объект хранится в одном экземпляре и заменяется по ID. Объекты делятся на три группы: "
        "входы, производные (считаются и кэшируются) и факты (их читают оценка и публикация)."
    )
    add_table(
        doc,
        ["Объект", "Группа", "Что хранит", "ID", "Версия"],
        [
            ("Homework", "вход", "файлы посылки (prog.py, check/*)", "<user>:<task>", "да"),
            ("TestPackage", "вход", "эталон, валидатор, тесты, настройки", "<task>@<package_tag>", "нет"),
            ("ParseReport", "вход", "хэш решения и диагностика разбора", "<user>:<task>", "да"),
            ("TestCase", "вход", "вход теста и его input_hash", "<author>:<task>/<name>", "да"),
            ("PackageStatus", "производный", "годен ли пакет", "ID пакета", "нет"),
            ("TestStatus", "производный", "валиден ли вход и какой ожидается вывод", "status_key", "нет"),
            ("RunResult", "производный", "результат запуска программы (кэш)", "run_key", "нет"),
            ("Outcome", "производный", "вердикт по сигнатуре запуска и ожидания", "outcome_key", "нет"),
            ("Verdict", "факт", "кто, какое решение, на каком тесте", "verdict_key", "нет"),
            ("TestRun", "факт", "снимок одного раунда тестирования", "<task>:<kind>", "да"),
        ],
        caption="Таблица 1. Объекты.",
        widths=[3.2, 2.4, 6.2, 3.4, 1.6],
        font_size=9,
    )

    # ------------------------------------------------------------------ БД
    doc.add_heading("2. Схема базы данных", level=1)
    doc.add_paragraph(
        "Это один файл SQLite. Все модули hworker используют один Base и один движок, поэтому старые "
        "таблицы (homework, check, solution…) и наши живут в одном файле. У каждой таблицы общий каркас: "
        "ID (PK), timestamp (PK), USER_ID, TASK_ID. Первичный ключ составной — поэтому версия объекта "
        "это просто ещё одна строка с тем же ID. Словари и списки хранятся как PickleType, байты — как "
        "LargeBinary. Хэши и ID хранятся как String, числа — Integer/Float, флаги — Boolean. "
        "Внешних ключей нет: связи логические, через хэши."
    )
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_picture(OUT_PNG, width=Cm(16.5))
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_run_font(p.add_run("Рисунок 1. Таблицы, колонки и логические ссылки (красным)."), size=9, italic=True, color=(90, 90, 90))

    doc.add_paragraph(
        "Рисунок 2 показывает ту же базу на примере одной таблицы: её колонки и типы, ключи и индексы, "
        "а ниже — где физически лежат строки: файл, WAL, страницы и B-tree."
    )
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_picture(OUT_PNG2, width=Cm(16.5))
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_run_font(
        p.add_run("Рисунок 2. Таблица verdict в деталях и её физическое хранение."),
        size=9, italic=True, color=(90, 90, 90),
    )

    doc.add_heading("2.1. Связи между таблицами", level=2)
    doc.add_paragraph(
        "Внешних ключей нет, поэтому база не проверяет ссылки сама. Вместо этого в строках лежат "
        "хэш-колонки, по которым объекты находят друг друга. Вот основные связи:"
    )
    add_table(
        doc,
        ["Откуда", "Куда", "Смысл"],
        [
            ("test_package.package_tag", "verdict.package_tag, test_run.package_tag", "какая версия пакета использовалась"),
            ("test_case.input_hash", "test_status, run_result, verdict", "какой вход теста проверялся"),
            ("parse_report.solution_hash", "verdict.solution_hash", "какая версия решения"),
            ("run_result.value_hash", "outcome.run_value_hash", "что вернул прогон"),
            ("test_status.expected_value_hash", "outcome.expected_value_hash", "какой ожидался вывод"),
            ("run_result.ID", "verdict.run_ID", "какой именно прогон дал результат"),
            ("verdict.run_value_hash, expected_value_hash", "outcome (те же два хэша + текущий compare)", "какая строка вердикта соответствует паре"),
            ("test_run.pool / solutions", "input_hash / solution_hash", "что входило в раунд (списки в Pickle)"),
        ],
        caption="Таблица 2. Логические ссылки (вместо внешних ключей).",
        widths=[5.2, 6.2, 5.8],
        font_size=9,
    )

    doc.add_heading("2.2. Как записываем и читаем", level=2)
    doc.add_paragraph("Запись идёт через store(obj). Порядок такой:")
    bullet(doc, "проверяем, что ID и timestamp заданы и ни одно поле не None;")
    bullet(doc, "переводим объект в строку таблицы (копируем поля в модель);")
    bullet(doc, "ищем старую строку: версионный объект — по (ID, timestamp), неверсионный — по ID;")
    bullet(doc, "старую строку удаляем, новую вставляем.")
    doc.add_paragraph(
        "Это замена по ключу, а не UPDATE: для версионного объекта так появляется новая версия, для "
        "неверсионного — старая строка замещается. store_many делает то же для списка объектов в одной "
        "сессии, чтобы было быстрее. Важно: SQLite работает в режиме AUTOCOMMIT, поэтому store_many — "
        "не одна атомарная транзакция."
    )
    doc.add_paragraph("Чтение идёт через search(Type, Criteria(...)):")
    bullet(doc, "SELECT по таблице с сортировкой по timestamp (сначала новые);")
    bullet(doc, "фильтры Criteria: ==, !=, <, >, like, startswith, in;")
    bullet(doc, "строки обратно превращаются в объекты; first=True даёт одну запись.")
    doc.add_paragraph(
        "Версионность: у версионных объектов один ID встречается с разными timestamp — так хранится "
        "история; search возвращает все версии, а потребитель берёт нужную. У неверсионных одна строка "
        "на ID — store её заменяет. Индексы стоят по хэш-колонкам (input_hash, program_hash, value_hash, "
        "solution_hash, expected_value_hash и т.д.): именно по ним ищут «кто зависит от этого входа» "
        "без полного перебора. Удаление — delete(Type, Criteria(...)); без критериев удаляет все строки "
        "таблицы."
    )

    # ---------------------------------------------------------------- хэши
    doc.add_heading("3. Хэши и почему это работает", level=1)
    doc.add_heading("3.1. Одинаковое содержимое — одинаковый ключ", level=2)
    doc.add_paragraph(
        "Ключ объекта считается из его содержимого. Одинаковые данные дают одинаковый ключ, разные — "
        "разный. Для набора файлов хэш не зависит от порядка: файлы сортируются по пути, в хэш входят "
        "и путь, и содержимое, и точка входа (prog.py или validator.py). Для теста ключ — это хэш его "
        "входа; два студента с одинаковым входом получают один и тот же ключ и делят один результат."
    )
    add_code(
        doc,
        "digest(data)               = sha256(data)\n"
        "files_digest(files, entry) = sha256(entry + все (путь + sha256(содержимого)) по порядку путей)",
    )

    doc.add_heading("3.2. Два хэша: как вычислить и что получилось", level=2)
    doc.add_paragraph(
        "У каждого производного объекта есть два разных хэша. Первый — ключ вычисления: в него входят "
        "хэши того, от чего объект зависит. Второй — хэш результата: в него входит то, что получилось. "
        "В базу объект кладётся под ключом вычисления, а вниз по конвейеру передаётся хэш результата."
    )
    add_code(
        doc,
        "ключ вычисления = H(тег, хэши зависимостей, параметры)\n"
        "хэш результата  = H(значение)\n"
        "в базе: ключ вычисления -> (значение, хэш результата)",
    )
    doc.add_paragraph(
        "Тег — это метка типа (\"run\", \"verdict\", \"outcome\"…), чтобы ключи разных видов объектов "
        "не могли совпасть. Пример: у прогона ключ H(\"run\", program, input, limits, env), а результат — "
        "H(termination, exit_code, stdout). Если программу переписали, но она ведёт себя так же, ключ "
        "прогона изменится, а хэш результата — нет. Значит, всё, что зависит от результата, "
        "пересчитывать не нужно."
    )

    doc.add_heading("3.3. Что пересчитывается при изменениях", level=2)
    doc.add_paragraph(
        "Ключ каждого объекта содержит только его прямые зависимости. Поэтому изменение одного входа "
        "меняет ключи только тех объектов, где этот вход есть."
    )
    add_table(
        doc,
        ["Что изменилось", "Что пересчитывается", "Что переиспользуется"],
        [
            ("Вход теста", "статус, прогоны и вердикты этого теста", "все остальные тесты"),
            ("Решение студента", "прогоны и вердикты этого решения", "другие решения"),
            ("Эталон", "ожидаемый вывод; вердикты — только где вывод изменился", "прогоны решений"),
            ("Валидатор", "валидность входов; пул", "прогоны решений"),
            ("Настройки сравнения", "только Outcome", "прогоны и факты Verdict"),
            ("Окружение", "прогоны, ожидания, валидность", "ничего (иначе нельзя)"),
        ],
        caption="Таблица 3. Частичная инвалидация по событиям.",
        widths=[4.0, 7.2, 6.0],
        font_size=9,
    )

    doc.add_heading("3.4. Почему это действительно работает", level=2)
    doc.add_paragraph("Ключ объекта — это хэш ровно тех входов, от которых объект зависит. Отсюда всего два случая.")
    doc.add_paragraph(
        "Случай 1: ни один вход не изменился. Тогда их хэши те же, значит ключ тот же, и в базе уже "
        "лежит результат, посчитанный из тех же входов. Вычисление детерминировано, поэтому результат "
        "будет тем же — его можно взять готовым."
    )
    doc.add_paragraph(
        "Случай 2: хотя бы один вход изменился. Тогда его хэш изменился (иначе это тот же вход), значит "
        "ключ объекта изменился, и старый результат лежит под другим ключом. Мы его не возьмём — "
        "посчитаем заново."
    )
    doc.add_paragraph(
        "Именно это и нужно: «не взять устаревшее» и «не посчитать лишнее» следуют из одного факта — "
        "ключ содержит все входы и только их."
    )
    doc.add_paragraph("Где можно ошибиться — всего два места:")
    bullet(doc, "Забыть вход. Тогда ключ не изменится, и мы возьмём устаревший результат.")
    bullet(doc, "Положить лишний вход. Тогда ключ изменится без нужды, и мы посчитаем лишнее.")
    doc.add_paragraph(
        "Поэтому в ключ кладут ровно прямые зависимости. Для прогона это программа, вход, лимиты и "
        "окружение. Для статуса — вход, решение валидатора и ожидаемый вывод. Для вердикта — версия "
        "решения, вход и сигнатура: результат прогона, ожидаемый вывод и настройки сравнения."
    )
    doc.add_paragraph(
        "Ещё одно свойство: вниз передаётся не ключ вычисления, а хэш результата. Если пересчёт дал тот "
        "же результат, его хэш не изменился, и зависящие объекты не трогаются — каскад останавливается "
        "на первом неизменившемся результате."
    )
    doc.add_paragraph(
        "Пример. Было два теста: t1 = b\"1\\n\" и t2 = b\"2\\n\", их хэши h1 и h2. Поменяли t1 на "
        "b\"4\\n\", получили h1'. Тогда:"
    )
    bullet(doc, "у статуса t1 ключ изменился (в нём h1), у статуса t2 — нет;")
    bullet(doc, "у прогона решения на t1 ключ изменился, на t2 — нет;")
    bullet(doc, "у вердикта по t1 ключ изменился (в нём h1), по t2 — нет.")
    doc.add_paragraph("Всё остальное переиспользуется. Это и есть частичная инвалидация.")
    doc.add_paragraph(
        "Смена эталона: пересчитываем ожидаемый вывод на всех тестах. Если для какого-то теста вывод "
        "не изменился, его хэш тот же — значит, Outcome и Verdict для этого теста не меняются. Смена "
        "сравнения: вердикт зависит от результата, ожидания и настроек сравнения; меняются только "
        "Outcome, а факты Verdict (кто/решение/тест) остаются."
    )
    doc.add_paragraph(
        "Когда схема может сломаться: если вычисление недетерминировано (тот же ключ, разный результат); "
        "если есть скрытый вход, которого нет в ключе; если хэш-функция даёт коллизии (для SHA-256 это "
        "практически исключено). Поэтому окружение, версии и лимиты входят в ключи, а недетерминированные "
        "метрики (cpu, wall) в хэш результата не включаются."
    )

    doc.add_heading("3.5. Зачем Outcome отдельно", level=2)
    doc.add_paragraph(
        "Строка вердикта — это чистая функция от трёх вещей: результата прогона, ожидаемого вывода и "
        "настроек сравнения. Мы храним её один раз на каждую различную комбинацию (Outcome), а факт "
        "Verdict хранит только «кто, какое решение, на каком тесте». Поэтому смена настроек сравнения "
        "пересчитывает различные комбинации, а не все пары. На нулевом прогоне это выглядит так:"
    )
    add_code(doc, "4 пары, 2 различные сигнатуры:\ncompare: outcomes_recomputed=2  facts_recomputed=0  runs_computed=0")

    doc.save(OUT_DOCX)
    print("saved", OUT_DOCX)


if __name__ == "__main__":
    build_diagram()
    build_storage_diagram()
    build_docx()

