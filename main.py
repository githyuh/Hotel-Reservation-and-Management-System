from hotel import Hotel
from repositories import SqliteHotelRepository
import console

def main():
    hotel = Hotel(SqliteHotelRepository())
    running = True
    while running:
        print("HOTEL MANAGEMENT SYSTEM")
        print("1. View Room Catalog & Status")
        print("2. Make a Reservation")
        print("3. View Guest Records")
        print("4. Add Room to Maintenance")
        print("5. View Hotel Statistics")
        print("6. View reservations")
        print("7. Check-in")
        print("8. Check-out")
        print("9. Cancel a Reservation")
        print("10. Add a service")
        print("11. Record a Payment")
        print("12. Show Invoice")
        print("13. Add a room")
        print("14. Search free rooms")
        print("15. Modify a reservation")
        print("16. Delete a room")
        print("17. Delete a guest")
        print("0. Exit")

        choice_text = input("Enter your choice (0-17): ")
        if not choice_text.isdigit():
            print("Invalid input")
            continue
        choice = int(choice_text)

        try:
            if choice == 1:
                console.view_catalog(hotel)
            elif choice == 2:
                console.new_reservation(hotel)
            elif choice == 3:
                console.view_guest_records(hotel)
            elif choice == 4:
                console.add_maintenance_menu(hotel)
            elif choice == 5:
                console.show_statistics(hotel)
            elif choice == 6:
                console.view_reservations(hotel)
            elif choice == 7:
                console.check_in_menu(hotel)
            elif choice == 8:
                console.check_out_menu(hotel)
            elif choice == 9:
                console.cancel_menu(hotel)
            elif choice == 10:
                console.add_service_menu(hotel)
            elif choice == 11:
                console.add_payment_menu(hotel)
            elif choice == 12:
                console.show_invoice(hotel)
            elif choice == 13:
                console.add_room_menu(hotel)
            elif choice == 14:
                console.free_rooms_menu(hotel)
            elif choice == 15:
                console.modify_menu(hotel)
            elif choice == 16:
                console.delete_room_menu(hotel)
            elif choice == 17:
                console.delete_guest_menu(hotel)
            elif choice == 0:
                print("Goodbye")
                running = False
            else:
                print("Invalid choice")
        except ValueError as error:
            print("[Error]", error)
        hotel.repository.save()


if __name__ == "__main__":
    main()