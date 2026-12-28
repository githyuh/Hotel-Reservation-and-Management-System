from typing import Protocol

from modules.guests import Guest
from modules.reservations import Reservation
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