import uuid
from database import get_connection


class Ticket:
    """Entity object responsible for all database reading and writing."""

    # ------------------------------------------------------------------ #
    # READ OPERATIONS                                                      #
    # ------------------------------------------------------------------ #

    def get_passenger(self, passenger_id):
        """Fetch a passenger by passenger ID. Returns dict or None."""
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT passenger_id, name FROM passengers WHERE passenger_id = ?",
                    (passenger_id,))
        row = cur.fetchone()
        conn.close()
        if row:
            return {"passenger_id": row[0], "name": row[1]}
        return None

    def get_train(self, train_number):
        """Fetch a train by train number. Returns dict or None."""
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "SELECT train_number, train_name, total_seats, available_seats "
            "FROM trains WHERE train_number = ?",
            (train_number,)
        )
        row = cur.fetchone()
        conn.close()
        if row:
            return {
                "train_number":    row[0],
                "train_name":      row[1],
                "total_seats":     row[2],
                "available_seats": row[3],
            }
        return None

    def check_seat_availability(self, train_number):
        """Return True if at least one seat is available, False otherwise."""
        train = self.get_train(train_number)
        return train is not None and train["available_seats"] > 0

    def check_duplicate_booking(self, passenger_id, train_number, journey_date):
        """Return True if an active booking already exists for this combination."""
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "SELECT COUNT(*) FROM bookings "
            "WHERE passenger_id = ? AND train_number = ? AND journey_date = ? "
            "AND booking_status != 'Cancelled'",
            (passenger_id, train_number, journey_date)
        )
        count = cur.fetchone()[0]
        conn.close()
        return count > 0

    def _next_seat_number(self, train_number):
        """Return the next seat number to assign (confirmed bookings + 1)."""
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "SELECT COUNT(*) FROM bookings "
            "WHERE train_number = ? AND booking_status = 'Confirmed'",
            (train_number,)
        )
        count = cur.fetchone()[0]
        conn.close()
        return str(count + 1)

    def _next_waitlist_number(self, train_number, journey_date):
        """Return the next WL sequence number for this train+date."""
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "SELECT COUNT(*) FROM bookings "
            "WHERE train_number = ? AND journey_date = ? AND booking_status = 'Waitlist'",
            (train_number, journey_date)
        )
        count = cur.fetchone()[0]
        conn.close()
        return count + 1

    # ------------------------------------------------------------------ #
    # WRITE OPERATIONS                                                     #
    # ------------------------------------------------------------------ #

    def reduce_seat_count(self, train_number):
        """Decrement available_seats by 1 for the given train."""
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "UPDATE trains SET available_seats = available_seats - 1 "
            "WHERE train_number = ? AND available_seats > 0",
            (train_number,)
        )
        conn.commit()
        conn.close()

    def add_to_waitlist(self, passenger_id, train_number, travel_class,
                        journey_date, quota_type):
        """Create a Waitlist booking and return its booking_id."""
        booking_id = "BK" + uuid.uuid4().hex[:8].upper()
        wl_num     = self._next_waitlist_number(train_number, journey_date)
        seat_number = f"WL{wl_num}"
        pnr_number  = "PNR" + uuid.uuid4().hex[:9].upper()

        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO bookings "
            "(booking_id, passenger_id, train_number, class, journey_date, "
            " quota_type, seat_number, pnr_number, payment_status, booking_status) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (booking_id, passenger_id, train_number, travel_class, journey_date,
             quota_type, seat_number, pnr_number, "Pending", "Waitlist")
        )
        conn.commit()
        conn.close()
        return booking_id

    def save_booking(self, passenger_id, train_number, travel_class,
                     journey_date, quota_type, seat_number, pnr_number,
                     payment_status, booking_status):
        """Insert a new booking row and return the generated booking_id."""
        booking_id = "BK" + uuid.uuid4().hex[:8].upper()

        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO bookings "
            "(booking_id, passenger_id, train_number, class, journey_date, "
            " quota_type, seat_number, pnr_number, payment_status, booking_status) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (booking_id, passenger_id, train_number, travel_class, journey_date,
             quota_type, seat_number, pnr_number, payment_status, booking_status)
        )
        conn.commit()
        conn.close()
        return booking_id

    def save_payment(self, booking_id, amount, payment_status):
        """Insert a payment row and return the generated payment_id."""
        payment_id = "PAY" + uuid.uuid4().hex[:8].upper()

        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO payments (payment_id, booking_id, amount, payment_status) "
            "VALUES (?, ?, ?, ?)",
            (payment_id, booking_id, amount, payment_status)
        )
        conn.commit()
        conn.close()
        return payment_id

    def get_booking_details(self, booking_id):
        """Return full booking details dict, or None if not found."""
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "SELECT b.booking_id, b.passenger_id, p.name, b.train_number, t.train_name, "
            "       b.class, b.journey_date, b.quota_type, b.seat_number, b.pnr_number, "
            "       b.payment_status, b.booking_status "
            "FROM bookings b "
            "JOIN passengers p ON b.passenger_id = p.passenger_id "
            "JOIN trains t     ON b.train_number  = t.train_number "
            "WHERE b.booking_id = ?",
            (booking_id,)
        )
        row = cur.fetchone()
        conn.close()
        if row:
            return {
                "booking_id":      row[0],
                "passenger_id":    row[1],
                "passenger_name":  row[2],
                "train_number":    row[3],
                "train_name":      row[4],
                "class":           row[5],
                "journey_date":    row[6],
                "quota_type":      row[7],
                "seat_number":     row[8],
                "pnr_number":      row[9],
                "payment_status":  row[10],
                "booking_status":  row[11],
            }
        return None
