import sqlite3
from flask import Flask, render_template, redirect, request, g, url_for

app = Flask(__name__)

DB_NAME = "events.db"

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_NAME)
        g.db.execute("PRAGMA foreign_keys = ON;")
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(exception):
    db = g.pop("db", None)
    if db is not None:
        db.close()

def create_db():
    db = get_db()
    cursor = db.cursor()

    # Створення таблиць
    cursor.executescript("""
        DROP TABLE IF EXISTS tickets;
        DROP TABLE IF EXISTS users;
        DROP TABLE IF EXISTS events;

        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL
        );

        CREATE TABLE events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL
        );

        CREATE TABLE tickets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            event_id INTEGER,
            price REAL NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(event_id) REFERENCES events(id)
        );
    """)

    # Заповнення даними
    cursor.executemany("INSERT INTO users (name) VALUES (?);", [
        ("Андрій",), ("Олена",), ("Ірина",), ("Богдан",)
    ])

    cursor.executemany("INSERT INTO events (title) VALUES (?);", [
        ("Концерт",), ("Вистава",), ("Фестиваль",)
    ])

    cursor.executemany("INSERT INTO tickets (user_id, event_id, price) VALUES (?, ?, ?);", [
        (1, 1, 600),
        (2, 1, 550),
        (3, 1, 200),
        (4, 2, 300),
        (1, 2, 350),
        (2, 2, 700),
        (3, 3, 100),
        (4, 3, 600),
        (1, 3, 800),
        (2, 3, 900),
    ])

    db.commit()
    cursor.close()

@app.route("/")
def index():
    db = get_db()
    cursor = db.cursor()

    cursor.execute("""
        SELECT tickets.id, users.name, events.title, tickets.price
        FROM tickets
        JOIN users ON tickets.user_id = users.id
        JOIN events ON tickets.event_id = events.id;
    """)
    tickets_info = cursor.fetchall()

    cursor.execute("""
        SELECT events.title, COUNT(tickets.id) as ticket_count
        FROM tickets
        JOIN events ON tickets.event_id = events.id
        GROUP BY events.title
        HAVING COUNT(tickets.id) > 5;
    """)
    popular_events = cursor.fetchall()

    cursor.execute("""
        SELECT DISTINCT users.name
        FROM tickets
        JOIN users ON tickets.user_id = users.id
        WHERE tickets.price > 500;
    """)
    rich_users = cursor.fetchall()

    cursor.close()

    return render_template("index.html",
                           tickets=tickets_info,
                           popular_events=popular_events,
                           rich_users=rich_users)

@app.route("/add_item", methods=["GET"])
def add_item():
    db = get_db()
    cursor = db.cursor()

    cursor.execute("SELECT id, name FROM users;")
    users = cursor.fetchall()
    cursor.execute("SELECT id, title FROM events;")
    events = cursor.fetchall()

    cursor.close()

    users = [{"id": u["id"], "name": u["name"]} for u in users]
    events = [{"id": e["id"], "title": e["title"]} for e in events]

    return render_template("add_item.html", users=users, events=events)

@app.route("/add_user", methods=["POST"])
def add_user():
    name = request.form.get("name")
    if not name:
        return redirect(url_for("add_item"))

    db = get_db()
    cursor = db.cursor()
    cursor.execute("INSERT INTO users (name) VALUES (?);", (name,))
    db.commit()
    cursor.close()
    return redirect(url_for("index"))

@app.route("/add_event", methods=["POST"])
def add_event():
    title = request.form.get("title")
    if not title:
        return redirect(url_for("add_item"))

    db = get_db()
    cursor = db.cursor()
    cursor.execute("INSERT INTO events (title) VALUES (?);", (title,))
    db.commit()
    cursor.close()
    return redirect(url_for("index"))

@app.route("/add_ticket", methods=["POST"])
def add_ticket():
    user_id = request.form.get("user_id")
    event_id = request.form.get("event_id")
    price = request.form.get("price")
    if not user_id or not event_id or not price:
        return redirect(url_for("add_item"))

    db = get_db()
    cursor = db.cursor()
    cursor.execute(
        "INSERT INTO tickets (user_id, event_id, price) VALUES (?, ?, ?);",
        (user_id, event_id, price)
    )
    db.commit()
    cursor.close()
    return redirect(url_for("index"))

if __name__ == "__main__":
    with app.app_context():
        create_db()
    app.run(debug=True)