# Hotel Reservation and Management System

## Project Goal
The goal of this project is to provide a streamlined, centralized system for managing daily hotel operations. It simplifies the process of tracking room availability, maintaining guest records, handling bookings, and monitoring key operational metrics.

## Project Structure
The project is organized into a main entry point and a modular package for core hotel functionalities:

```text
Hotel-Reservation-and-Management-System/
├── main.py                 # Entry point to launch the application
├── README.md               # Project documentation
└── modules/                # Core functional modules
    ├── guests.py           # Guest profile and record management
    ├── reservations.py     # Reservations, services, payments, and billing
    ├── rooms.py            # Room inventory and status tracking
    └── statistics.py       # Operational reporting and analytics
```

## Reservation features
The reservation module uses simple Python classes:

- `Reservation` stores a guest's stay, services, payments, and status.
- `Service` stores an extra service and its quantity.
- `Payment` stores a deposit, payment, or refund.

Reservations support check-in, check-out, and cancellation. The invoice shows
the accommodation cost, extra services, cancellation fee when applicable,
payments, and remaining balance.
