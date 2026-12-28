import os
import sqlite3
import threading
from datetime import date, datetime
from typing import Protocol

from modules.guests import Guest
from modules.reservations import Payment, Reservation, RoomStay, Service
from modules.rooms import Maintenance, Room


class HotelRepository(Protocol):
    def list_rooms(self): ...
    def get_room(self, number): ...
    def add_room(self, room): ...
    def list_guests(self): ...
    def get_guest(self, guest_id): ...
    def add_guest(self, guest): ...
    def list_reservations(self): ...
    def get_reservation(self, identifier): ...
    def add_reservation(self, reservation): ...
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

    def list_guests(self):
        return self._guests

    def get_guest(self, guest_id):
        try:
            return self._guests[guest_id]
        except KeyError:
            raise ValueError(f"guest {guest_id} not found") from None

    def add_guest(self, guest):
        self._guests[guest.guest_id] = guest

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

    def list_maintenance(self):
        return self._maintenance

    def add_maintenance(self, maintenance):
        self._maintenance.append(maintenance)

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
