"""cancel.py - all the features of the shop.

Reads and saves shop.txt, finds a booking, works out the time left,
calculates the refund and frees the delivery slot.
"""

import os
from datetime import datetime, timedelta

# shop.txt is always looked for in the same folder as this file
FILE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shop.txt")
DATE_FORMAT = "%Y-%m-%d %H:%M"     # example: 2026-12-08 09:00

# Shop rules (change a number here to change the rule)
RETURN_DAYS = 7      # returns allowed within 7 days of delivery
LATE_HOURS = 12      # shipped and less than 12 hours to the slot = very late
LATE_PERCENT = 50    # refund % for a very late cancellation


# ------------------------------------------------ dates

def to_date(text):
    """'2026-12-08 09:00' -> datetime.   '-' -> None"""
    if text == "-":
        return None
    return datetime.strptime(text, DATE_FORMAT)


def date_text(date):
    """datetime -> '2026-12-08 09:00'.   None -> '-'"""
    if date is None:
        return "-"
    return date.strftime(DATE_FORMAT)


def hours_to_text(hours):
    """30.5 -> '1 day(s) 6 hour(s)'"""
    days = int(hours // 24)
    hrs = int(hours % 24)
    if days > 0:
        return f"{days} day(s) {hrs} hour(s)"
    if hrs > 0:
        return f"{hrs} hour(s)"
    return f"{int(hours * 60)} minute(s)"


# ------------------------------------------------ file

def load_data():
    """Read shop.txt. Returns two dictionaries: slots and bookings."""
    slots = {}
    bookings = {}
    with open(FILE_PATH, "r") as file:
        lines = file.readlines()

    for line in lines:
        line = line.strip()
        if line == "" or line.startswith("#"):
            continue                       # skip empty lines and comments
        parts = line.split("|")
        try:
            if parts[0] == "SLOT":
                start = parts[3].split("-")[0]          # "09:00-12:00" -> "09:00"
                slots[parts[1]] = {
                    "id": parts[1],
                    "date": parts[2],
                    "time": parts[3],
                    "capacity": int(parts[4]),
                    "booked": int(parts[5]),
                    "start": to_date(parts[2] + " " + start),
                }
            elif parts[0] == "BOOKING":
                bookings[parts[1]] = {
                    "id": parts[1],
                    "customer": parts[2],
                    "product": parts[3],
                    "price": float(parts[4]),
                    "delivery": float(parts[5]),
                    "slot": parts[6],
                    "status": parts[7],
                    "shipped": to_date(parts[8]),
                    "delivered": to_date(parts[9]),
                }
        except (IndexError, ValueError):
            print("Warning: skipped a broken line in shop.txt ->", line)

    return slots, bookings


def save_data(slots, bookings):
    """Write all slots and bookings back to shop.txt."""
    with open(FILE_PATH, "w") as file:
        file.write("# Online Shop - delivery slots and bookings (made-up sample data)\n")
        file.write("# SLOT|slot_id|date|time|capacity|booked\n")
        file.write("# BOOKING|id|customer|product|price|delivery|slot_id|status|shipped|delivered\n")
        for s in slots.values():
            file.write(f"SLOT|{s['id']}|{s['date']}|{s['time']}|{s['capacity']}|{s['booked']}\n")
        for b in bookings.values():
            file.write(f"BOOKING|{b['id']}|{b['customer']}|{b['product']}|{b['price']:.2f}|"
                       f"{b['delivery']:.2f}|{b['slot']}|{b['status']}|"
                       f"{date_text(b['shipped'])}|{date_text(b['delivered'])}\n")


# ------------------------------------------------ the 4 steps

def find_booking(bookings, booking_id):
    """Step 1: find a booking by ID. Returns None if it does not exist."""
    return bookings.get(booking_id.strip().upper())


def time_left(booking, slot, now):
    """Step 2: work out the time left.

    Returns (hours, sentence). hours is negative when the time has passed.
    """
    if booking["status"] == "DELIVERED" and booking["delivered"] is not None:
        deadline = booking["delivered"] + timedelta(days=RETURN_DAYS)
        hours = (deadline - now).total_seconds() / 3600
        if hours >= 0:
            return hours, f"{hours_to_text(hours)} left to return the item"
        return hours, f"Return time ended {hours_to_text(-hours)} ago"

    if slot is None:
        return 0, "Delivery slot not found"
    hours = (slot["start"] - now).total_seconds() / 3600
    if hours >= 0:
        return hours, f"{hours_to_text(hours)} left before the delivery slot"
    return hours, f"Delivery slot started {hours_to_text(-hours)} ago"


def calculate_refund(booking, slot, now):
    """Step 3: calculate the refund. Changes nothing.

    Returns (allowed, refund, reason).
    """
    status = booking["status"]
    price = booking["price"]

    if status == "CANCELLED" or status == "RETURNED":
        return False, 0, f"This booking is already {status.lower()}."

    if status == "BOOKED":
        return True, price + booking["delivery"], "Not shipped yet: full refund (price + delivery)."

    hours, _ = time_left(booking, slot, now)

    if status == "SHIPPED":
        if hours >= LATE_HOURS:
            return True, price, "Already shipped: price refunded, delivery charge kept."
        return True, price * LATE_PERCENT / 100, f"Out for delivery: only {LATE_PERCENT}% refunded."

    if status == "DELIVERED":
        if booking["delivered"] is None:
            return False, 0, "Delivery date is missing, return cannot be checked."
        if hours >= 0:
            return True, price, f"Delivered within {RETURN_DAYS} days: return allowed, price refunded."
        return False, 0, f"Delivered more than {RETURN_DAYS} days ago: return not allowed."

    return False, 0, f"Unknown status '{status}'."


def free_slot(slot):
    """Step 4: free the delivery slot (one more place opens up)."""
    if slot is None:
        return "Delivery slot not found, nothing to free."
    if slot["booked"] > 0:
        slot["booked"] = slot["booked"] - 1
    open_places = slot["capacity"] - slot["booked"]
    return f"Slot {slot['id']} freed: {open_places} of {slot['capacity']} places now open."


def cancel_booking(slots, bookings, booking, now):
    """Cancel (before delivery) or return (after delivery), then save.

    Returns (done, refund, message).
    """
    slot = slots.get(booking["slot"])
    allowed, refund, reason = calculate_refund(booking, slot, now)
    if not allowed:
        return False, 0, reason

    if booking["status"] == "DELIVERED":
        booking["status"] = "RETURNED"
        message = "Item returned. The slot was already used, so there is nothing to free."
    else:
        booking["status"] = "CANCELLED"
        message = free_slot(slot)

    save_data(slots, bookings)
    return True, refund, message
