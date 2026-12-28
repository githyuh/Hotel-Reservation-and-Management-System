import unittest
from datetime import date, timedelta

from hotel import Hotel
from web import create_app


class HotelWebTests(unittest.TestCase):
    def setUp(self):
        self.hotel = Hotel()
        self.hotel.add_room(101, "standard", 2, 100.0)
        self.app = create_app(self.hotel)
        self.app.config.update(TESTING=True)
        self.client = self.app.test_client()
        self.arrival = date.today() + timedelta(days=3)
        self.departure = self.arrival + timedelta(days=2)

    def create_reservation(self):
        return self.client.post(
            "/reservations",
            data={
                "guest_id": "guest-web",
                "guest_name": "Web Guest",
                "phone": "12345678",
                "email": "guest@example.com",
                "arrival": self.arrival.isoformat(),
                "departure": self.departure.isoformat(),
                "room_number": "101",
                "occupants": "2",
                "discount": "0",
            },
        )

    def test_dashboard_and_room_catalog_render(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        response = self.client.get("/rooms")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"101", response.data)

    def test_reservation_uses_stable_id_and_supports_invoice_actions(self):
        response = self.create_reservation()

        self.assertEqual(response.status_code, 303)
        reservation = self.hotel.reservations[0]
        self.assertIn(reservation.reservation_id, response.location)
        detail = self.client.get(response.location)
        self.assertEqual(detail.status_code, 200)
        self.assertIn(b"Web Guest", detail.data)

        service_response = self.client.post(
            response.location,
            data={"action": "add_service", "service_index": "0", "quantity": "2"},
        )
        self.assertEqual(service_response.status_code, 303)
        self.assertEqual(reservation.service_total(), 30.0)

    def test_booking_validation_errors_are_presented(self):
        response = self.client.post(
            "/reservations",
            data={
                "guest_id": "guest-web",
                "guest_name": "Web Guest",
                "phone": "12345678",
                "arrival": self.departure.isoformat(),
                "departure": self.arrival.isoformat(),
                "room_number": "101",
                "occupants": "2",
                "discount": "0",
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn(b"departure must be after arrival", response.data)

    def test_availability_guest_search_and_reports_render(self):
        response = self.create_reservation()
        self.assertEqual(response.status_code, 303)

        self.assertEqual(
            self.client.get(
                "/availability",
                query_string={"arrival": self.arrival.isoformat(), "departure": self.departure.isoformat()},
            ).status_code,
            200,
        )
        self.assertIn(b"Web Guest", self.client.get("/guests?q=Web").data)
        self.assertEqual(self.client.get("/statistics").status_code, 200)

    def test_missing_reservation_is_not_found(self):
        self.assertEqual(self.client.get("/reservations/not-a-real-id").status_code, 404)

    def test_guest_history_contact_update_and_maintenance(self):
        self.assertEqual(self.create_reservation().status_code, 303)
        guest_page = self.client.get("/guests/guest-web")
        self.assertEqual(guest_page.status_code, 200)
        self.assertIn(b"Web Guest", guest_page.data)
        self.assertIn(b"RESERVATION HISTORY", guest_page.data)

        response = self.client.post(
            "/guests/guest-web", data={"phone": "+1 555 1234", "email": "new@example.com"}
        )
        self.assertEqual(response.status_code, 303)
        self.assertEqual(self.hotel.get_guest("guest-web").email, "new@example.com")

        maintenance_start = self.departure + timedelta(days=1)
        maintenance_end = maintenance_start + timedelta(days=2)
        response = self.client.post(
            "/maintenance",
            data={
                "room_number": "101",
                "start": maintenance_start.isoformat(),
                "end": maintenance_end.isoformat(),
                "description": "Inspection",
            },
        )
        self.assertEqual(response.status_code, 303)
        self.assertEqual(len(self.hotel.maintenance), 1)

    def test_check_in_and_check_out_actions(self):
        arrival = date.today()
        departure = arrival + timedelta(days=1)
        response = self.client.post(
            "/reservations",
            data={
                "guest_id": "same-day-guest",
                "guest_name": "Same Day Guest",
                "phone": "12345678",
                "arrival": arrival.isoformat(),
                "departure": departure.isoformat(),
                "room_number": "101",
                "occupants": "1",
                "discount": "0",
            },
        )
        reservation = self.hotel.reservations[0]

        response = self.client.post(
            response.location, data={"action": "check_in"}
        )
        self.assertEqual(response.status_code, 303)
        self.assertEqual(reservation.status, "checked_in")

        response = self.client.post(
            response.location, data={"action": "check_out"}
        )
        self.assertEqual(response.status_code, 303)
        self.assertEqual(reservation.status, "checked_out")

    def test_room_inventory_can_be_created_and_taken_out_of_service(self):
        response = self.client.post(
            "/rooms",
            data={"number": "202", "category": "deluxe", "capacity": "3", "price": "160"},
        )
        self.assertEqual(response.status_code, 303)
        self.assertEqual(self.hotel.get_room(202).category, "deluxe")

        response = self.client.post(
            "/rooms/202/update", data={"price": "175", "in_service": "false"}
        )
        self.assertEqual(response.status_code, 303)
        self.assertEqual(self.hotel.get_room(202).price, 175.0)
        self.assertFalse(self.hotel.get_room(202).in_service)

    def test_reservation_dates_room_payment_and_cancellation(self):
        self.hotel.add_room(202, "deluxe", 3, 160.0)
        response = self.create_reservation()
        reservation = self.hotel.reservations[0]
        detail_url = response.location

        new_arrival = self.arrival + timedelta(days=1)
        new_departure = self.departure + timedelta(days=1)
        response = self.client.post(
            detail_url,
            data={
                "action": "modify_dates",
                "arrival": new_arrival.isoformat(),
                "departure": new_departure.isoformat(),
            },
        )
        self.assertEqual(response.status_code, 303)
        self.assertEqual(reservation.arrival, new_arrival)

        response = self.client.post(
            detail_url,
            data={"action": "change_room", "old_room": "101", "new_room": "202"},
        )
        self.assertEqual(response.status_code, 303)
        self.assertEqual(reservation.stays[0].room.number, 202)

        self.client.post(
            detail_url,
            data={"action": "add_payment", "kind": "deposit", "amount": "100"},
        )
        self.assertEqual(reservation.paid(), 100.0)
        response = self.client.post(detail_url, data={"action": "cancel"})
        self.assertEqual(response.status_code, 303)
        self.assertEqual(reservation.status, "cancelled")
        self.assertEqual(reservation.balance(), 0.0)


if __name__ == "__main__":
    unittest.main()