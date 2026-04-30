import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "railway.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def reset_database():
    """Drop all tables and recreate with clean seed data."""
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("DROP TABLE IF EXISTS payments")
    cur.execute("DROP TABLE IF EXISTS bookings")
    cur.execute("DROP TABLE IF EXISTS trains")
    cur.execute("DROP TABLE IF EXISTS passengers")

    cur.execute("""
        CREATE TABLE passengers (
            passenger_id TEXT PRIMARY KEY,
            name         TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE trains (
            train_number    TEXT PRIMARY KEY,
            train_name      TEXT NOT NULL,
            total_seats     INTEGER NOT NULL,
            available_seats INTEGER NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE bookings (
            booking_id     TEXT PRIMARY KEY,
            passenger_id   TEXT NOT NULL,
            train_number   TEXT NOT NULL,
            class          TEXT NOT NULL,
            journey_date   TEXT NOT NULL,
            quota_type     TEXT NOT NULL,
            seat_number    TEXT,
            pnr_number     TEXT,
            payment_status TEXT NOT NULL DEFAULT 'Pending',
            booking_status TEXT NOT NULL DEFAULT 'Pending',
            FOREIGN KEY (passenger_id) REFERENCES passengers(passenger_id),
            FOREIGN KEY (train_number) REFERENCES trains(train_number)
        )
    """)

    cur.execute("""
        CREATE TABLE payments (
            payment_id     TEXT PRIMARY KEY,
            booking_id     TEXT NOT NULL,
            amount         REAL NOT NULL,
            payment_status TEXT NOT NULL,
            FOREIGN KEY (booking_id) REFERENCES bookings(booking_id)
        )
    """)

    # Seed passengers
    cur.execute("INSERT INTO passengers VALUES ('P001', 'Aadit')")
    cur.execute("INSERT INTO passengers VALUES ('P002', 'Rohan')")

    # Seed trains: Rajdhani has 5 available seats; Shatabdi has 0 (waitlist testing)
    cur.execute("INSERT INTO trains VALUES ('12345', 'Rajdhani',  100, 5)")
    cur.execute("INSERT INTO trains VALUES ('67890', 'Shatabdi',   50, 0)")

    conn.commit()
    conn.close()
    print("[DB] Database reset to clean state.")
