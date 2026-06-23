import sqlite3
from flask import g, current_app
from werkzeug.security import generate_password_hash


def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(current_app.config['DATABASE'])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(e=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    db.executescript('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            phone TEXT DEFAULT '',
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'client',
            must_change_credentials INTEGER DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS services (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            key TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            duration INTEGER NOT NULL,
            price REAL NOT NULL,
            active INTEGER DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id INTEGER NOT NULL,
            service_id INTEGER NOT NULL,
            booking_date TEXT NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            note TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'pending',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (client_id) REFERENCES users(id),
            FOREIGN KEY (service_id) REFERENCES services(id)
        );
    ''')

    # Pocetne vrijednosti
    if not db.execute("SELECT id FROM users WHERE role='admin'").fetchone():
        db.execute(
            "INSERT INTO users (username, email, password_hash, role, must_change_credentials) "
            "VALUES (?, ?, ?, ?, ?)",
            ('admin', 'admin@barberly.com',
             generate_password_hash('admin123'), 'admin', 1)
        )

    
    if not db.execute("SELECT id FROM services").fetchone():
        db.executemany(
            "INSERT INTO services (key, name, duration, price) VALUES (?, ?, ?, ?)",
            [
                ('haircut', 'Šišanje',         30, 15.0),
                ('beard',   'Brada',           15, 10.0),
                ('combo',   'Šišanje + Brada', 45, 20.0),
            ]
        )

    db.commit()
