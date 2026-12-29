-- Hotel Reservation and Management System - SQLite schema
-- Run with PRAGMA foreign_keys = ON on every connection.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS room (
    room_number   INTEGER PRIMARY KEY,
    category      TEXT    NOT NULL CHECK (category IN ('standard', 'deluxe', 'suite')),
    capacity      INTEGER NOT NULL CHECK (capacity BETWEEN 1 AND 10),
    nightly_price REAL    NOT NULL CHECK (nightly_price > 0),
    in_service    INTEGER NOT NULL DEFAULT 1 CHECK (in_service IN (0, 1))
);

CREATE TABLE IF NOT EXISTS guest (
    guest_id  TEXT PRIMARY KEY,          -- CIN or passport number (BR23: unique)
    full_name TEXT NOT NULL,
    phone     TEXT NOT NULL,
    email     TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS service (
    service_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    service_name TEXT NOT NULL UNIQUE,
    price        REAL NOT NULL CHECK (price > 0)
);

CREATE TABLE IF NOT EXISTS reservation (
    reservation_id   TEXT PRIMARY KEY,
    guest_id         TEXT NOT NULL REFERENCES guest(guest_id) ON DELETE RESTRICT,
    booking_date     TEXT NOT NULL DEFAULT (date('now')),
    arrival_date     TEXT NOT NULL,
    departure_date   TEXT NOT NULL,
    status           TEXT NOT NULL DEFAULT 'confirmed'
                     CHECK (status IN ('confirmed', 'checked_in', 'checked_out', 'cancelled')),
    discount         REAL NOT NULL DEFAULT 0 CHECK (discount BETWEEN 0 AND 30),
    cancellation_fee REAL NOT NULL DEFAULT 0 CHECK (cancellation_fee >= 0),
    check_in_time    TEXT,
    check_out_time   TEXT,
    CHECK (departure_date > arrival_date)
);

-- "Includes": one row per room in a reservation
CREATE TABLE IF NOT EXISTS reservation_room (
    reservation_id  TEXT    NOT NULL REFERENCES reservation(reservation_id) ON DELETE CASCADE,
    room_number     INTEGER NOT NULL REFERENCES room(room_number) ON DELETE RESTRICT,
    occupants       INTEGER NOT NULL CHECK (occupants >= 1),
    price_per_night REAL    NOT NULL CHECK (price_per_night > 0),
    PRIMARY KEY (reservation_id, room_number)
);

-- "Uses": its own usage_id, so the same service can be added on several days
CREATE TABLE IF NOT EXISTS service_usage (
    usage_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    reservation_id TEXT    NOT NULL REFERENCES reservation(reservation_id) ON DELETE CASCADE,
    service_id     INTEGER NOT NULL REFERENCES service(service_id) ON DELETE RESTRICT,
    quantity       INTEGER NOT NULL CHECK (quantity >= 1),
    unit_price     REAL    NOT NULL CHECK (unit_price > 0),
    usage_date     TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS payment (
    payment_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    reservation_id TEXT NOT NULL REFERENCES reservation(reservation_id) ON DELETE CASCADE,
    payment_date   TEXT NOT NULL,
    amount         REAL NOT NULL CHECK (amount > 0),
    payment_type   TEXT NOT NULL CHECK (payment_type IN ('deposit', 'payment', 'refund')),
    method         TEXT
);

CREATE TABLE IF NOT EXISTS maintenance (
    maintenance_id TEXT PRIMARY KEY,
    room_number    INTEGER NOT NULL REFERENCES room(room_number) ON DELETE CASCADE,
    start_date     TEXT NOT NULL,
    end_date       TEXT NOT NULL,
    description    TEXT NOT NULL DEFAULT '',
    CHECK (end_date > start_date)
);

-- The four built-in services of the application
INSERT OR IGNORE INTO service (service_name, price) VALUES
    ('Breakfast', 15.0),
    ('Laundry', 10.0),
    ('Parking', 8.0),
    ('Airport transfer', 40.0);
