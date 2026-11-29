import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).with_name("chess_diary.db")

CATEGORIES = ["Дебют", "Мітельшпіль", "Ендшпіль", "Тактика", "Атака"]
FORMATS = ["Бліц", "Рапід", "Класика", "Задача"]
STATUSES = ["У черзі", "В роботі", "Розібрано"]

SEED_ENTRIES = [
    ("Сицилійський захист: варіант Найдорфа", 2024, "Рапід", "Дебют", "В роботі", None),
    ("Мат двома турами на останній лінії", 2025, "Задача", "Тактика", "У черзі", None),
    ("Туровий ендшпіль: позиція Філідора", 2023, "Класика", "Ендшпіль", "У черзі", None),
    ("Іспанська партія: закритий варіант", 2024, "Бліц", "Дебют", "В роботі", None),
    ("Жертва слона на h7 (грецький подарунок)", 2022, "Задача", "Атака", "Розібрано", 8),
    ("Ферзевий гамбіт: центральний прорив", 2025, "Рапід", "Мітельшпіль", "Розібрано", 9),
]


def get_conn(db_path: Path = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path: Path = DB_PATH, seed: bool = True) -> None:
    with get_conn(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE
            );
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                year INTEGER NOT NULL,
                format TEXT NOT NULL,
                category_id INTEGER NOT NULL,
                status TEXT NOT NULL,
                rating INTEGER,
                FOREIGN KEY (category_id) REFERENCES categories(id)
            );
            """
        )

        if seed and conn.execute("SELECT COUNT(*) FROM categories;").fetchone()[0] == 0:
            for cat in CATEGORIES:
                conn.execute("INSERT INTO categories (name) VALUES (?);", (cat,))

        if seed and conn.execute("SELECT COUNT(*) FROM entries;").fetchone()[0] == 0:
            cat_rows = conn.execute("SELECT id, name FROM categories;").fetchall()
            cat_map = {r["name"]: r["id"] for r in cat_rows}
            for title, year, fmt, cat, status, rating in SEED_ENTRIES:
                conn.execute(
                    """
                    INSERT INTO entries (title, year, format, category_id, status, rating)
                    VALUES (?, ?, ?, ?, ?, ?);
                    """,
                    (title, year, fmt, cat_map[cat], status, rating),
                )


def _validate(title: str, year: int, fmt: str, category_id: int, status: str, rating: int | None, db_path: Path = DB_PATH) -> tuple[str, int | None]:
    clean = (title or "").strip()
    if not clean:
        raise ValueError("Назва не може бути порожньою.")
    if year < 1500 or year > 2100:
        raise ValueError("Некоректний рік.")
    if fmt not in FORMATS:
        raise ValueError("Невідомий формат.")
    if status not in STATUSES:
        raise ValueError("Невідомий статус.")

    with get_conn(db_path) as conn:
        cat_row = conn.execute("SELECT id FROM categories WHERE id = ?;", (category_id,)).fetchone()
        if cat_row is None:
            raise ValueError("Невідома категорія.")

        existing = conn.execute("SELECT id, title FROM entries;").fetchall()
        for row in existing:
            if row["title"].casefold() == clean.casefold():
                raise ValueError("Запис із такою назвою вже існує.")

    if status == "Розібрано":
        if rating is None or not (1 <= int(rating) <= 10):
            raise ValueError("Для статусу «Розібрано» потрібна оцінка від 1 до 10.")
        final_rating = int(rating)
    else:
        if rating is not None:
            raise ValueError("Оцінка задається лише для статусу «Розібрано».")
        final_rating = None

    return clean, final_rating


def get_categories(db_path: Path = DB_PATH) -> list[sqlite3.Row]:
    with get_conn(db_path) as conn:
        return conn.execute("SELECT id, name FROM categories ORDER BY id;").fetchall()


def get_entries(
    query: str = "",
    category: str = "Усі категорії",
    status: str = "Усі статуси",
    db_path: Path = DB_PATH,
) -> list[dict]:
    sql = """
        SELECT e.id, e.title, e.year, e.format, c.name AS category, e.status, e.rating
        FROM entries e
        JOIN categories c ON e.category_id = c.id
        ORDER BY e.id ASC;
    """
    with get_conn(db_path) as conn:
        rows = [dict(r) for r in conn.execute(sql).fetchall()]

    q = (query or "").strip().casefold()
    res = []
    for r in rows:
        if q and q not in r["title"].casefold():
            continue
        if category != "Усі категорії" and r["category"] != category:
            continue
        if status != "Усі статуси" and r["status"] != status:
            continue
        res.append(r)
    return res


def get_stats(db_path: Path = DB_PATH) -> dict:
    with get_conn(db_path) as conn:
        total = conn.execute("SELECT COUNT(*) FROM entries;").fetchone()[0]
        solved = conn.execute("SELECT COUNT(*) FROM entries WHERE status = 'Розібрано';").fetchone()[0]
        avg_val = conn.execute(
            "SELECT AVG(rating) FROM entries WHERE status = 'Розібрано' AND rating IS NOT NULL;"
        ).fetchone()[0]
    return {
        "total": total,
        "solved": solved,
        "avg_rating": round(float(avg_val), 1) if avg_val is not None else None,
    }


def add_entry(
    title: str,
    year: int,
    fmt: str,
    category_id: int,
    status: str,
    rating: int | None,
    db_path: Path = DB_PATH,
) -> None:
    clean, final_rating = _validate(title, year, fmt, category_id, status, rating, db_path)
    with get_conn(db_path) as conn:
        conn.execute(
            """
            INSERT INTO entries (title, year, format, category_id, status, rating)
            VALUES (?, ?, ?, ?, ?, ?);
            """,
            (clean, int(year), fmt, int(category_id), status, final_rating),
        )


def update_entry(
    entry_id: int,
    title: str,
    year: int,
    fmt: str,
    category_id: int,
    status: str,
    rating: int | None,
    db_path: Path = DB_PATH,
) -> None:
    clean = (title or "").strip()
    if not clean:
        raise ValueError("Назва не може бути порожньою.")
    if year < 1500 or year > 2100:
        raise ValueError("Некоректний рік.")
    if fmt not in FORMATS:
        raise ValueError("Невідомий формат.")
    if status not in STATUSES:
        raise ValueError("Невідомий статус.")

    with get_conn(db_path) as conn:
        cat_row = conn.execute("SELECT id FROM categories WHERE id = ?;", (category_id,)).fetchone()
        if cat_row is None:
            raise ValueError("Невідома категорія.")

        existing = conn.execute("SELECT id, title FROM entries WHERE id != ?;", (entry_id,)).fetchall()
        for row in existing:
            if row["title"].casefold() == clean.casefold():
                raise ValueError("Запис із такою назвою вже існує.")

        if status == "Розібрано":
            if rating is None or not (1 <= int(rating) <= 10):
                raise ValueError("Для статусу «Розібрано» потрібна оцінка від 1 до 10.")
            final_rating = int(rating)
        else:
            final_rating = None

        conn.execute(
            """
            UPDATE entries
            SET title = ?, year = ?, format = ?, category_id = ?, status = ?, rating = ?
            WHERE id = ?;
            """,
            (clean, int(year), fmt, int(category_id), status, final_rating, int(entry_id)),
        )


def delete_entry(entry_id: int, db_path: Path = DB_PATH) -> None:
    with get_conn(db_path) as conn:
        conn.execute("DELETE FROM entries WHERE id = ?;", (int(entry_id),))


def pick_unsolved_by_category(category_name: str, db_path: Path = DB_PATH) -> dict | None:
    sql = """
        SELECT e.id, e.title, e.year, e.format, c.name AS category, e.status
        FROM entries e
        JOIN categories c ON e.category_id = c.id
        WHERE c.name = ? AND e.status != 'Розібрано'
        ORDER BY e.id ASC
        LIMIT 1;
    """
    with get_conn(db_path) as conn:
        row = conn.execute(sql, (category_name,)).fetchone()
        return dict(row) if row else None