import unittest
from datetime import date, timedelta

from hotel import Hotel
from modules.statistics import Statistics
from repositories import InMemoryHotelRepository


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


if __name__ == "__main__":
    unittest.main()