import os
import sqlite3
<<<<<<< HEAD
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path
from threading import RLock
=======
import threading
from datetime import date, datetime
>>>>>>> 11b0895940f83731545119b254c004afd9e3652c
from typing import Protocol

from modules.guests import Guest
from modules.reservations import Payment, Reservation, RoomStay, Service
from modules.rooms import Maintenance, Room


class HotelRepository(Protocol):
    def list_rooms(self): ...
    def get_room(self, number): ...
    def add_room(self, room): ...
    def save_room(self, room): ...
    def list_guests(self): ...
    def get_guest(self, guest_id): ...
    def add_guest(self, guest): ...
    def save_guest(self, guest): ...
    def list_reservations(self): ...
    def get_reservation(self, identifier): ...
    def add_reservation(self, reservation): ...
    def save_reservation(self, reservation): ...
    def list_maintenance(self): ...
    def add_maintenance(self, maintenance): ...
    def delete_room(self, room): ...
    def delete_guest(self, guest_id): ...


class InMemoryHotelRepository:
    def __init__(self):
        self._rooms = []
        self._guests = {}
        self._reservations = []
        self._maintenance = []

    def list_rooms(self):
        return self._rooms

    def get_room(self, number):
        for room in self._rooms:
            if room.number == number:
                return room
        raise ValueError(f"room {number} not found")

    def add_room(self, room):
        if any(existing.number == room.number for existing in self._rooms):
            raise ValueError(f"room {room.number} already exists")
        self._rooms.append(room)

    def save_room(self, room):
        return None

    def list_guests(self):
        return self._guests

    def get_guest(self, guest_id):
        try:
            return self._guests[guest_id]
        except KeyError:
            raise ValueError(f"guest {guest_id} not found") from None

    def add_guest(self, guest):
        self._guests[guest.guest_id] = guest

    def save_guest(self, guest):
        return None

    def list_reservations(self):
        return self._reservations

    def get_reservation(self, identifier):
        if isinstance(identifier, str):
            for reservation in self._reservations:
                if reservation.reservation_id == identifier:
                    return reservation
        elif 1 <= identifier <= len(self._reservations):
            return self._reservations[identifier - 1]
        raise ValueError("reservation does not exist")

    def add_reservation(self, reservation):
        self._reservations.append(reservation)

    def save_reservation(self, reservation):
        return None

    def list_maintenance(self):
        return self._maintenance

    def add_maintenance(self, maintenance):
        self._maintenance.append(maintenance)

<<<<<<< HEAD

class SQLiteHotelRepository:
    def __init__(self, db_path=None):
        configured_path = db_path or os.environ.get("HOTEL_DATABASE_PATH", "hotel.db")
        self.db_path = Path(configured_path).expanduser().resolve()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = RLock()
        self._rooms = []
        self._guests = {}
        self._reservations = []
        self._maintenance = []
        self._initialize_schema()
        self._load_objects()

    @contextmanager
    def _connection(self):
        with self._lock:
            connection = sqlite3.connect(self.db_path, timeout=10)
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys = ON")
            try:
                yield connection
                connection.commit()
            except Exception:
                connection.rollback()
                raise
            finally:
                connection.close()

    def _initialize_schema(self):
        schema = """
        CREATE TABLE IF NOT EXISTS rooms (
            number INTEGER PRIMARY KEY,
            category TEXT NOT NULL,
            capacity INTEGER NOT NULL,
            price REAL NOT NULL,
            in_service INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS guests (
            guest_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            phone TEXT NOT NULL,
            email TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS reservations (
            reservation_id TEXT PRIMARY KEY,
            guest_id TEXT NOT NULL REFERENCES guests(guest_id),
            arrival TEXT NOT NULL,
            departure TEXT NOT NULL,
            discount REAL NOT NULL,
            status TEXT NOT NULL,
            cancellation_fee REAL NOT NULL,
            check_in_time TEXT,
            check_out_time TEXT
        );
        CREATE TABLE IF NOT EXISTS reservation_stays (
            reservation_id TEXT NOT NULL REFERENCES reservations(reservation_id) ON DELETE CASCADE,
            room_number INTEGER NOT NULL REFERENCES rooms(number),
            occupants INTEGER NOT NULL,
            price_per_night REAL NOT NULL,
            PRIMARY KEY (reservation_id, room_number)
        );
        CREATE TABLE IF NOT EXISTS services (
            service_id INTEGER PRIMARY KEY AUTOINCREMENT,
            reservation_id TEXT NOT NULL REFERENCES reservations(reservation_id) ON DELETE CASCADE,
            name TEXT NOT NULL,
            unit_price REAL NOT NULL,
            quantity INTEGER NOT NULL,
            usage_date TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS payments (
            payment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            reservation_id TEXT NOT NULL REFERENCES reservations(reservation_id) ON DELETE CASCADE,
            kind TEXT NOT NULL,
            amount REAL NOT NULL,
            pay_date TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS maintenance (
            maintenance_id TEXT PRIMARY KEY,
            room_number INTEGER NOT NULL REFERENCES rooms(number),
            start TEXT NOT NULL,
            end TEXT NOT NULL,
            description TEXT NOT NULL
        );
        PRAGMA user_version = 1;
        """
        with self._connection() as connection:
            connection.executescript(schema)

    def _load_objects(self):
        from modules.reservations import Payment, Reservation, RoomStay, Service

        with self._connection() as connection:
            self._rooms = [
                Room(row["number"], row["category"], row["capacity"], row["price"], bool(row["in_service"]))
                for row in connection.execute("SELECT * FROM rooms ORDER BY number")
            ]
            room_by_number = {room.number: room for room in self._rooms}
            self._guests = {
                row["guest_id"]: Guest(row["guest_id"], row["name"], row["phone"], row["email"])
                for row in connection.execute("SELECT * FROM guests ORDER BY guest_id")
            }
            stay_rows = connection.execute("SELECT * FROM reservation_stays ORDER BY reservation_id, room_number").fetchall()
            stays_by_reservation = {}
            for row in stay_rows:
                room = room_by_number[row["room_number"]]
                stay = RoomStay.restore(room, row["occupants"], row["price_per_night"])
                stays_by_reservation.setdefault(row["reservation_id"], []).append(stay)

            self._reservations = []
            reservation_rows = connection.execute("SELECT * FROM reservations ORDER BY rowid").fetchall()
            for row in reservation_rows:
                reservation = Reservation(
                    row["guest_id"],
                    date.fromisoformat(row["arrival"]),
                    date.fromisoformat(row["departure"]),
                    stays_by_reservation.get(row["reservation_id"], []),
                    row["discount"],
                )
                reservation.reservation_id = row["reservation_id"]
                reservation.status = row["status"]
                reservation.cancellation_fee = row["cancellation_fee"]
                reservation.check_in_time = datetime.fromisoformat(row["check_in_time"]) if row["check_in_time"] else None
                reservation.check_out_time = datetime.fromisoformat(row["check_out_time"]) if row["check_out_time"] else None
                for service_row in connection.execute(
                    "SELECT * FROM services WHERE reservation_id = ? ORDER BY service_id",
                    (reservation.reservation_id,),
                ):
                    service = Service(service_row["name"], service_row["unit_price"], service_row["quantity"])
                    service.usage_date = date.fromisoformat(service_row["usage_date"])
                    reservation.services.append(service)
                for payment_row in connection.execute(
                    "SELECT * FROM payments WHERE reservation_id = ? ORDER BY payment_id",
                    (reservation.reservation_id,),
                ):
                    payment = Payment(payment_row["kind"], payment_row["amount"])
                    payment.pay_date = date.fromisoformat(payment_row["pay_date"])
                    reservation.payments.append(payment)
                self._reservations.append(reservation)

            self._maintenance = [
                Maintenance(
                    room_by_number[row["room_number"]],
                    date.fromisoformat(row["start"]),
                    date.fromisoformat(row["end"]),
                    row["description"],
                )
                for row in connection.execute("SELECT * FROM maintenance ORDER BY rowid")
            ]
            maintenance_rows = connection.execute("SELECT maintenance_id FROM maintenance ORDER BY rowid").fetchall()
            for item, row in zip(self._maintenance, maintenance_rows):
                item.maintenance_id = row["maintenance_id"]

    def list_rooms(self):
        return self._rooms

    def get_room(self, number):
        for room in self._rooms:
            if room.number == number:
                return room
        raise ValueError(f"room {number} not found")

    def add_room(self, room):
        try:
            with self._connection() as connection:
                connection.execute(
                    "INSERT INTO rooms (number, category, capacity, price, in_service) VALUES (?, ?, ?, ?, ?)",
                    (room.number, room.category, room.capacity, room.price, int(room.in_service)),
                )
        except sqlite3.IntegrityError:
            raise ValueError(f"room {room.number} already exists") from None
        self._rooms.append(room)

    def save_room(self, room):
        with self._connection() as connection:
            connection.execute(
                "UPDATE rooms SET category = ?, capacity = ?, price = ?, in_service = ? WHERE number = ?",
                (room.category, room.capacity, room.price, int(room.in_service), room.number),
            )

    def list_guests(self):
        return self._guests

    def get_guest(self, guest_id):
        try:
            return self._guests[guest_id]
        except KeyError:
            raise ValueError(f"guest {guest_id} not found") from None

    def add_guest(self, guest):
        with self._connection() as connection:
            connection.execute(
                "INSERT INTO guests (guest_id, name, phone, email) VALUES (?, ?, ?, ?)",
                (guest.guest_id, guest.name, guest.phone, guest.email),
            )
        self._guests[guest.guest_id] = guest

    def save_guest(self, guest):
        with self._connection() as connection:
            connection.execute(
                "UPDATE guests SET name = ?, phone = ?, email = ? WHERE guest_id = ?",
                (guest.name, guest.phone, guest.email, guest.guest_id),
            )

    def list_reservations(self):
        return self._reservations

    def get_reservation(self, identifier):
        if isinstance(identifier, str):
            for reservation in self._reservations:
                if reservation.reservation_id == identifier:
                    return reservation
        elif isinstance(identifier, int) and 1 <= identifier <= len(self._reservations):
            return self._reservations[identifier - 1]
        raise ValueError("reservation does not exist")

    def add_reservation(self, reservation):
        self.save_reservation(reservation)
        self._reservations.append(reservation)

    def save_reservation(self, reservation):
        with self._connection() as connection:
            connection.execute(
                """INSERT INTO reservations
                (reservation_id, guest_id, arrival, departure, discount, status, cancellation_fee, check_in_time, check_out_time)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(reservation_id) DO UPDATE SET
                guest_id=excluded.guest_id, arrival=excluded.arrival, departure=excluded.departure,
                discount=excluded.discount, status=excluded.status, cancellation_fee=excluded.cancellation_fee,
                check_in_time=excluded.check_in_time, check_out_time=excluded.check_out_time""",
                (
                    reservation.reservation_id,
                    reservation.guest_id,
                    reservation.arrival.isoformat(),
                    reservation.departure.isoformat(),
                    reservation.discount,
                    reservation.status,
                    reservation.cancellation_fee,
                    reservation.check_in_time.isoformat() if reservation.check_in_time else None,
                    reservation.check_out_time.isoformat() if reservation.check_out_time else None,
                ),
            )
            connection.execute("DELETE FROM reservation_stays WHERE reservation_id = ?", (reservation.reservation_id,))
            connection.executemany(
                "INSERT INTO reservation_stays (reservation_id, room_number, occupants, price_per_night) VALUES (?, ?, ?, ?)",
                [
                    (reservation.reservation_id, stay.room.number, stay.occupants, stay.price_per_night)
                    for stay in reservation.stays
                ],
            )
            connection.execute("DELETE FROM services WHERE reservation_id = ?", (reservation.reservation_id,))
            connection.executemany(
                "INSERT INTO services (reservation_id, name, unit_price, quantity, usage_date) VALUES (?, ?, ?, ?, ?)",
                [
                    (reservation.reservation_id, service.name, service.unit_price, service.quantity, service.usage_date.isoformat())
                    for service in reservation.services
                ],
            )
            connection.execute("DELETE FROM payments WHERE reservation_id = ?", (reservation.reservation_id,))
            connection.executemany(
                "INSERT INTO payments (reservation_id, kind, amount, pay_date) VALUES (?, ?, ?, ?)",
                [
                    (reservation.reservation_id, payment.kind, payment.amount, payment.pay_date.isoformat())
                    for payment in reservation.payments
                ],
            )

    def list_maintenance(self):
        return self._maintenance

    def add_maintenance(self, maintenance):
        with self._connection() as connection:
            connection.execute(
                "INSERT INTO maintenance (maintenance_id, room_number, start, end, description) VALUES (?, ?, ?, ?, ?)",
                (
                    maintenance.maintenance_id,
                    maintenance.room.number,
                    maintenance.start.isoformat(),
                    maintenance.end.isoformat(),
                    maintenance.desc,
                ),
            )
        self._maintenance.append(maintenance)
=======
    def delete_room(self, room):
        self._maintenance = [m for m in self._maintenance if m.room is not room]
        self._rooms.remove(room)

    def delete_guest(self, guest_id):
        del self._guests[guest_id]


class SqliteHotelRepository(InMemoryHotelRepository):
    """Same as the in-memory repository, but the data is loaded from hotel.db
    when the app starts and saved back to hotel.db by save()."""

    def __init__(self, path=None, schema=None):
        super().__init__()
        folder = os.path.dirname(os.path.abspath(__file__))
        self.path = path or os.path.join(folder, "hotel.db")
        schema = schema or os.path.join(folder, "schema.sql")
        self.lock = threading.Lock()
        self.conn = sqlite3.connect(self.path, check_same_thread=False)
        self.conn.execute("PRAGMA foreign_keys = ON")
        with open(schema) as f:
            self.conn.executescript(f.read())
        self.load()

    def load(self):
        c = self.conn
        for number, category, capacity, price, in_service in c.execute(
                "SELECT room_number, category, capacity, nightly_price, in_service FROM room ORDER BY room_number"):
            self._rooms.append(Room(number, category, capacity, price, bool(in_service)))

        for guest_id, name, phone, email in c.execute(
                "SELECT guest_id, full_name, phone, email FROM guest ORDER BY rowid"):
            self._guests[guest_id] = Guest(guest_id, name, phone, email)

        for mid, number, start, end, desc in c.execute(
                "SELECT maintenance_id, room_number, start_date, end_date, description FROM maintenance ORDER BY rowid"):
            m = Maintenance(self.get_room(number), date.fromisoformat(start), date.fromisoformat(end), desc)
            m.maintenance_id = mid
            self._maintenance.append(m)

        rows = c.execute(
            "SELECT reservation_id, guest_id, arrival_date, departure_date, status, discount, "
            "cancellation_fee, check_in_time, check_out_time FROM reservation ORDER BY rowid").fetchall()
        for rid, guest_id, arrival, departure, status, discount, fee, check_in, check_out in rows:
            stays = []
            for number, occupants, price in c.execute(
                    "SELECT room_number, occupants, price_per_night FROM reservation_room "
                    "WHERE reservation_id = ? ORDER BY rowid", (rid,)):
                stay = object.__new__(RoomStay)      # skip the capacity check, the data was already checked
                stay.room = self.get_room(number)
                stay.occupants = occupants
                stay.price_per_night = price
                stays.append(stay)
            res = Reservation(guest_id, date.fromisoformat(arrival), date.fromisoformat(departure), stays, discount)
            res.reservation_id = rid
            res.status = status
            res.cancellation_fee = fee
            res.check_in_time = datetime.fromisoformat(check_in) if check_in else None
            res.check_out_time = datetime.fromisoformat(check_out) if check_out else None
            for name, unit_price, quantity, usage_date in c.execute(
                    "SELECT s.service_name, u.unit_price, u.quantity, u.usage_date FROM service_usage u "
                    "JOIN service s ON s.service_id = u.service_id WHERE u.reservation_id = ? "
                    "ORDER BY u.usage_id", (rid,)):
                service = Service(name, unit_price, quantity)
                service.usage_date = date.fromisoformat(usage_date)
                res.services.append(service)
            for kind, amount, pay_date in c.execute(
                    "SELECT payment_type, amount, payment_date FROM payment WHERE reservation_id = ? "
                    "ORDER BY payment_id", (rid,)):
                payment = Payment(kind, amount)
                payment.pay_date = date.fromisoformat(pay_date)
                res.payments.append(payment)
            self._reservations.append(res)

    def save(self):
        """Write everything in memory to hotel.db (all or nothing)."""
        with self.lock, self.conn:
            c = self.conn
            for table in ("payment", "service_usage", "reservation_room", "reservation",
                          "maintenance", "guest", "room"):
                c.execute(f"DELETE FROM {table}")
            for r in self._rooms:
                c.execute("INSERT INTO room VALUES (?, ?, ?, ?, ?)",
                          (r.number, r.category, r.capacity, r.price, int(r.in_service)))
            for g in self._guests.values():
                c.execute("INSERT INTO guest VALUES (?, ?, ?, ?)", (g.guest_id, g.name, g.phone, g.email))
            for m in self._maintenance:
                c.execute("INSERT INTO maintenance VALUES (?, ?, ?, ?, ?)",
                          (m.maintenance_id, m.room.number, m.start.isoformat(), m.end.isoformat(), m.desc))
            for res in self._reservations:
                c.execute(
                    "INSERT INTO reservation (reservation_id, guest_id, arrival_date, departure_date, status, "
                    "discount, cancellation_fee, check_in_time, check_out_time) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (res.reservation_id, res.guest_id, res.arrival.isoformat(), res.departure.isoformat(),
                     res.status, res.discount, res.cancellation_fee,
                     res.check_in_time.isoformat() if res.check_in_time else None,
                     res.check_out_time.isoformat() if res.check_out_time else None))
                for stay in res.stays:
                    c.execute("INSERT INTO reservation_room VALUES (?, ?, ?, ?)",
                              (res.reservation_id, stay.room.number, stay.occupants, stay.price_per_night))
                for s in res.services:
                    row = c.execute("SELECT service_id FROM service WHERE service_name = ?", (s.name,)).fetchone()
                    if row is None:
                        row = (c.execute("INSERT INTO service (service_name, price) VALUES (?, ?)",
                                         (s.name, s.unit_price)).lastrowid,)
                    c.execute("INSERT INTO service_usage (reservation_id, service_id, quantity, unit_price, usage_date) "
                              "VALUES (?, ?, ?, ?, ?)",
                              (res.reservation_id, row[0], s.quantity, s.unit_price, s.usage_date.isoformat()))
                for p in res.payments:
                    c.execute("INSERT INTO payment (reservation_id, payment_date, amount, payment_type) "
                              "VALUES (?, ?, ?, ?)",
                              (res.reservation_id, p.pay_date.isoformat(), p.amount, p.kind))
>>>>>>> 11b0895940f83731545119b254c004afd9e3652c
