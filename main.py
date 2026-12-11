"""main.py - the menu. Run it with:  python main.py"""

from datetime import datetime

import cancel


def money(amount):
    return f"Rs. {amount:.2f}"


def ask_for_booking(bookings):
    """Ask for a booking ID. Returns the booking, or None with a message."""
    booking_id = input("Enter booking ID (example B101): ")
    if booking_id.strip() == "":
        print("Error: booking ID cannot be empty.")
        return None
    booking = cancel.find_booking(bookings, booking_id)
    if booking is None:
        print(f"Error: no booking found with ID '{booking_id.strip().upper()}'.")
    return booking


# ------------------------------------------------ menu options

def view_bookings(slots, bookings):                       # option 1
    print(f"\n{'ID':<6}{'Customer':<16}{'Product':<20}{'Total':>12}  {'Slot':<24}Status")
    print("-" * 88)
    for b in bookings.values():
        slot = slots.get(b["slot"])
        slot_text = f"{slot['date']} {slot['time']}" if slot else "not found"
        total = b["price"] + b["delivery"]
        print(f"{b['id']:<6}{b['customer']:<16}{b['product']:<20}{money(total):>12}  "
              f"{slot_text:<24}{b['status']}")


def find_a_booking(slots, bookings, now):                 # option 2
    b = ask_for_booking(bookings)
    if b is None:
        return
    slot = slots.get(b["slot"])
    _, time_text = cancel.time_left(b, slot, now)
    print(f"\nBooking   : {b['id']}")
    print(f"Customer  : {b['customer']}")
    print(f"Product   : {b['product']}")
    print(f"Price     : {money(b['price'])} + delivery {money(b['delivery'])}")
    print(f"Slot      : {slot['date'] + ' ' + slot['time'] if slot else 'not found'}")
    print(f"Status    : {b['status']}")
    print(f"Shipped   : {cancel.date_text(b['shipped'])}")
    print(f"Delivered : {cancel.date_text(b['delivered'])}")
    print(f"Time      : {time_text}")


def check_refund(slots, bookings, now):                   # option 3
    b = ask_for_booking(bookings)
    if b is None:
        return
    slot = slots.get(b["slot"])
    _, time_text = cancel.time_left(b, slot, now)
    allowed, refund, reason = cancel.calculate_refund(b, slot, now)
    print(f"\n{b['id']} - {b['product']} ({b['status']})")
    print(f"Time   : {time_text}")
    print(f"Rule   : {reason}")
    if allowed:
        print(f"Refund : {money(refund)}")
    else:
        print("Cancel / return is not allowed.")


def cancel_or_return(slots, bookings, now):               # option 4
    b = ask_for_booking(bookings)
    if b is None:
        return
    slot = slots.get(b["slot"])
    allowed, refund, reason = cancel.calculate_refund(b, slot, now)
    print(f"\n{b['id']} - {b['product']} for {b['customer']} ({b['status']})")
    print(f"Rule   : {reason}")
    if not allowed:
        print("Cancel / return is not allowed.")
        return
    print(f"Refund : {money(refund)}")

    answer = input("Are you sure? (y/n): ").strip().lower()
    if answer != "y" and answer != "yes":
        print("Nothing changed.")
        return

    try:
        _, refund, message = cancel.cancel_booking(slots, bookings, b, now)
    except OSError:
        print("Error: could not save shop.txt. Please close it if it is open and try again.")
        return
    print(f"\nDone! Booking {b['id']} is now {b['status']}.")
    print(f"{money(refund)} will be refunded to the customer.")
    print(message)


def view_slots(slots):                                    # option 5
    print(f"\n{'Slot':<6}{'Date':<12}{'Time':<14}{'Booked':>8}{'Open':>6}")
    print("-" * 46)
    for s in slots.values():
        open_places = s["capacity"] - s["booked"]
        print(f"{s['id']:<6}{s['date']:<12}{s['time']:<14}{s['booked']:>5}/{s['capacity']:<2}{open_places:>6}")


def set_time():                                           # option 6
    """Returns the new test time, or None to use the real clock."""
    text = input("Enter date and time (YYYY-MM-DD HH:MM), or just press Enter for the real time: ").strip()
    if text == "":
        print("Using the real current time.")
        return None
    try:
        new_time = datetime.strptime(text, cancel.DATE_FORMAT)
        print(f"Time set to {cancel.date_text(new_time)}.")
        return new_time
    except ValueError:
        print("Error: wrong format. Example: 2026-12-07 10:30")
        return "keep"


# ------------------------------------------------ main loop

MENU = """
===== Online Shop: Cancellation and Refund =====
1. View all bookings
2. Find a booking
3. Check refund (no changes)
4. Cancel / return a booking
5. View delivery slots
6. Set current date and time (for testing)
0. Exit"""


def main():
    try:
        slots, bookings = cancel.load_data()
    except FileNotFoundError:
        print("Error: shop.txt not found. Keep it in the same folder as main.py.")
        return

    test_time = None          # None = use the real clock

    while True:
        now = test_time or datetime.now()
        print(MENU)
        print(f"(time used: {cancel.date_text(now)})")
        choice = input("Choose an option: ").strip()

        try:
            if choice == "1":
                view_bookings(slots, bookings)
            elif choice == "2":
                find_a_booking(slots, bookings, now)
            elif choice == "3":
                check_refund(slots, bookings, now)
            elif choice == "4":
                cancel_or_return(slots, bookings, now)
            elif choice == "5":
                view_slots(slots)
            elif choice == "6":
                new_time = set_time()
                if new_time != "keep":
                    test_time = new_time
            elif choice == "0":
                print("Goodbye!")
                break
            else:
                print("Invalid choice. Please enter a number from 0 to 6.")
        except Exception as error:      # safety net: the program never crashes
            print("Something went wrong:", error)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):   # Ctrl+C or Ctrl+D
        print("\nGoodbye!")
