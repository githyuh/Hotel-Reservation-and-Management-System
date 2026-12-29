import unittest
from datetime import date, timedelta
from tempfile import TemporaryDirectory

from hotel import Hotel
from modules.statistics import Statistics
from repositories import InMemoryHotelRepository, SQLiteHotelRepository
from main import create_demo_hotel


class HotelWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.hotel = Hotel()
        self.hotel.add_room(101, "standard", 2, 100.0)
        self.hotel.register_guest("guest-1", "Taylor Guest", "12345678")
        self.arrival = date.today() + timedelta(days=3)
        self.departure = self.arrival + timedelta(days=2)

    def test_booking_blocks_overlapping_dates_but_allows_adjacent_dates(self):
        self.hotel.book("guest-1", self.arrival, self.departure, [(101, 2)])

        self.assertEqual(self.hotel.free_rooms(self.arrival, self.departure), [])
        self.assertEqual(
            [room.number for room in self.hotel.free_rooms(self.departure, self.departure + timedelta(days=1))],
            [101],
        )

    def test_reservations_have_stable_ids_without_changing_console_number_lookup(self):
        reservation = self.hotel.book("guest-1", self.arrival, self.departure, [(101, 2)])

        self.assertTrue(reservation.reservation_id)
        self.assertIs(self.hotel.get_reservation(reservation.reservation_id), reservation)
        self.assertIs(self.hotel.get_reservation(1), reservation)

    def test_hotel_can_share_an_injected_repository(self):
        repository = InMemoryHotelRepository()
        first_hotel = Hotel(repository)
        first_hotel.add_room(202, "deluxe", 3, 150.0)
        second_hotel = Hotel(repository)

        self.assertEqual(second_hotel.get_room(202).price, 150.0)

    def test_maintenance_blocks_overlapping_booking_dates(self):
        room = self.hotel.get_room(101)
        self.hotel.add_maintenance(room, self.arrival, self.departure)

        self.assertTrue(self.hotel.maintenance[0].maintenance_id)
        self.assertEqual(self.hotel.free_rooms(self.arrival, self.departure), [])
        with self.assertRaisesRegex(ValueError, "not available"):
            self.hotel.book("guest-1", self.arrival, self.departure, [(101, 1)])

    def test_invoice_tracks_services_payments_and_cancellation_refund(self):
        reservation = self.hotel.book("guest-1", self.arrival, self.departure, [(101, 2)])
        reservation.add_payment("deposit", 200.0)

        fee, refund = reservation.cancel()

        self.assertEqual(fee, 0.0)
        self.assertEqual(refund, 200.0)
        self.assertEqual(reservation.invoice_total(), 0.0)
        self.assertEqual(reservation.paid(), 0.0)
        self.assertEqual(reservation.balance(), 0.0)

    def test_service_and_payment_update_invoice_balance(self):
        reservation = self.hotel.book("guest-1", self.arrival, self.departure, [(101, 2)])
        reservation.add_service("Breakfast", 15.0, 2)
        reservation.add_payment("deposit", 50.0)

        self.assertEqual(reservation.total_price(), 200.0)
        self.assertEqual(reservation.service_total(), 30.0)
        self.assertEqual(reservation.invoice_total(), 230.0)
        self.assertEqual(reservation.balance(), 180.0)

    def test_statistics_report_booking_revenue_and_occupancy(self):
        self.hotel.book("guest-1", self.arrival, self.departure, [(101, 2)])
        statistics = Statistics(self.hotel)

        self.assertEqual(statistics.reservations(self.arrival, self.departure), 1)
        self.assertEqual(statistics.revenue(self.arrival, self.departure), (200.0, 0))
        self.assertEqual(
            statistics.occupancy(self.arrival, self.departure - timedelta(days=1)),
            100.0,
        )

    def test_sqlite_repository_restores_related_records_after_reopen(self):
        with TemporaryDirectory() as directory:
            database_path = f"{directory}/hotel.sqlite3"
            repository = SQLiteHotelRepository(database_path)
            hotel = Hotel(repository)
            hotel.add_room(101, "standard", 2, 100.0)
            hotel.add_room(202, "deluxe", 3, 160.0)
            hotel.register_guest("persistent-guest", "Persistent Guest", "12345678", "old@example.com")
            reservation = hotel.book(
                "persistent-guest", self.arrival, self.departure, [(101, 2)]
            )
            hotel.modify(
                reservation.reservation_id,
                self.arrival + timedelta(days=1),
                self.departure + timedelta(days=1),
            )
            hotel.change_room(reservation.reservation_id, 101, 202)
            hotel.update_room(202, capacity=1)
            hotel.add_service(reservation.reservation_id, "Breakfast", 15.0, 2)
            hotel.add_payment(reservation.reservation_id, "deposit", 20.0)
            hotel.update_guest("persistent-guest", email="new@example.com")
            hotel.update_room(101, price=110.0)
            hotel.add_maintenance(
                hotel.get_room(101),
                self.departure + timedelta(days=2),
                self.departure + timedelta(days=3),
                "Inspection",
            )

            reopened = SQLiteHotelRepository(database_path)
            reopened_hotel = Hotel(reopened)
            restored = reopened_hotel.get_reservation(reservation.reservation_id)

            self.assertEqual(reopened_hotel.get_guest("persistent-guest").email, "new@example.com")
            self.assertIs(restored.stays[0].room, reopened_hotel.get_room(202))
            self.assertEqual(restored.arrival, self.arrival + timedelta(days=1))
            self.assertEqual(restored.stays[0].price_per_night, 160.0)
            self.assertEqual(restored.stays[0].occupants, 2)
            self.assertEqual(reopened_hotel.get_room(202).capacity, 1)
            self.assertEqual(reopened_hotel.get_room(101).price, 110.0)
            self.assertEqual(restored.services[0].total(), 30.0)
            self.assertEqual(restored.paid(), 20.0)
            self.assertEqual(reopened_hotel.maintenance[0].desc, "Inspection")

    def test_demo_rooms_are_seeded_once_for_an_injected_repository(self):
        repository = InMemoryHotelRepository()

        first_hotel = create_demo_hotel(repository)
        second_hotel = create_demo_hotel(repository)

        self.assertEqual(len(first_hotel.rooms), 4)
        self.assertEqual(len(second_hotel.rooms), 4)


if __name__ == "__main__":
    unittest.main()