import os
import sys
import sqlite3
from datetime import date, timedelta
from werkzeug.security import generate_password_hash


DB_PATH = os.environ.get('DATABASE', 'barberly.db')


def flush_database(seed_demo=False):



    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
        print(f"  Obrisano: {DB_PATH}")


    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")

    conn.executescript('''
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            phone TEXT DEFAULT '',
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'client',
            must_change_credentials INTEGER DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE services (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            key TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            duration INTEGER NOT NULL,
            price REAL NOT NULL,
            active INTEGER DEFAULT 1
        );
        CREATE TABLE bookings (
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

    # Default admin
    conn.execute(
        "INSERT INTO users (username, email, password_hash, role, must_change_credentials) "
        "VALUES (?, ?, ?, ?, ?)",
        ('admin', 'admin@barberly.com',
         generate_password_hash('admin123'), 'admin', 1)
    )

    # Default services
    conn.executemany(
        "INSERT INTO services (key, name, duration, price) VALUES (?, ?, ?, ?)",
        [
            ('haircut', 'Šišanje',         30, 15.0),
            ('beard',   'Brada',           15, 10.0),
            ('combo',   'Šišanje + Brada', 45, 20.0),
        ]
    )
    print("  Kreirane tabele: users, services, bookings")
    print("  Admin račun: admin / admin123")
    print("  Usluge: Šišanje, Brada, Combo")

    # Dummy podaci
    if seed_demo:

        clients = [
            ('marko', 'marko@email.com', '061111222', generate_password_hash('demo1234'), 'client'),
            ('ana',   'ana@email.com',   '062333444', generate_password_hash('demo1234'), 'client'),
            ('emir',  'emir@email.com',  '063555666', generate_password_hash('demo1234'), 'client'),
        ]
        conn.executemany(
            "INSERT INTO users (username, email, phone, password_hash, role) VALUES (?, ?, ?, ?, ?)",
            clients
        )


        d = date.today()
        while d.weekday() > 5:
            d += timedelta(days=1)


        bookings = [
            (2, 1, d.isoformat(), '09:00', '09:30', '', 'approved'),
            (3, 3, d.isoformat(), '10:00', '10:45', 'Klasičan fade', 'pending'),
            (4, 2, d.isoformat(), '11:00', '11:15', '', 'pending'),
            (2, 1, (d + timedelta(days=1)).isoformat(), '14:00', '14:30', '', 'pending'),
        ]
        conn.executemany(
            "INSERT INTO bookings (client_id, service_id, booking_date, start_time, end_time, note, status) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            bookings
        )
        print(f"  Demo klijenti: marko, ana, emir (lozinka: demo1234)")
        print(f"  Demo termini: {len(bookings)} rezervacija")

    conn.commit()
    conn.close()
    print()
    print("  Baza uspješno resetovana!")


if __name__ == '__main__':
    print()
    print("  ╔═══════════════════════════════╗")
    print("  ║   Barberly — Database Reset   ║")
    print("  ╚═══════════════════════════════╝")
    print()

    seed = '--seed' in sys.argv
    force = '--force' in sys.argv

    if not force:
        action = "reset + demo podaci" if seed else "reset (čista baza)"
        answer = input(f"  Akcija: {action}\n  Nastavi? (y/n): ")
        if answer.lower() != 'y':
            print("  Otkazano.")
            sys.exit(0)

    print()
    flush_database(seed_demo=seed)
