import re
import uuid
from datetime import date, datetime, timedelta

from ticket import Ticket
from payment_controller import PaymentController, PaymentError


class ValidationError(Exception):
    """Raised when any input validation rule is violated."""
    pass


class BookingError(Exception):
    """Raised when a booking business rule is violated."""
    pass


class TicketController:
    """
    Control object that receives inputs from TicketForm, enforces every
    business rule, and orchestrates Ticket + PaymentController.
    """

    VALID_CLASSES  = ["Sleeper", "AC", "First Class"]
    VALID_QUOTAS   = ["General", "Tatkal"]
    BASE_FARES     = {"Sleeper": 500, "AC": 1000, "First Class": 1500}
    TATKAL_SURCHARGE = 300
    MAX_BOOKING_DAYS = 120

    def __init__(self):
        self.ticket             = Ticket()
        self.payment_controller = PaymentController()

    # ------------------------------------------------------------------ #
    # VALIDATION HELPERS                                                   #
    # ------------------------------------------------------------------ #

    def _validate_passenger_id(self, passenger_id):
        if not passenger_id or passenger_id.strip() == "":
            raise ValidationError("Passenger ID cannot be empty.")
        pid = passenger_id.strip()
        if len(pid) < 3:
            raise ValidationError(
                "Passenger ID must be at least 3 characters long.")
        if len(pid) > 15:
            raise ValidationError(
                "Passenger ID must not exceed 15 characters.")
        if not re.match(r'^[A-Za-z0-9]+$', pid):
            raise ValidationError(
                "Passenger ID must contain only alphanumeric characters.")
        return pid

    def _validate_train_number(self, train_number):
        if not train_number or str(train_number).strip() == "":
            raise ValidationError("Train number cannot be empty.")
        tn = str(train_number).strip()
        if not tn.isdigit():
            raise ValidationError("Train number must be numeric.")
        return tn

    def _validate_class(self, travel_class):
        if travel_class not in self.VALID_CLASSES:
            raise ValidationError(
                f"Invalid class. Must be one of: {', '.join(self.VALID_CLASSES)}.")
        return travel_class

    def _validate_journey_date(self, journey_date_str):
        # Format check
        try:
            journey_date = datetime.strptime(
                str(journey_date_str).strip(), "%Y-%m-%d").date()
        except (ValueError, TypeError):
            raise ValidationError(
                "Invalid date format. Please use YYYY-MM-DD.")

        today = date.today()

        # Must be strictly in the future (not today)
        if journey_date <= today:
            raise ValidationError(
                "Journey date must be in the future (not today or in the past).")

        # Must not be more than 120 days away
        if journey_date > today + timedelta(days=self.MAX_BOOKING_DAYS):
            raise ValidationError(
                f"Journey date cannot be more than {self.MAX_BOOKING_DAYS} "
                "days from today.")

        return str(journey_date_str).strip()

    def _validate_quota(self, quota_type):
        if quota_type not in self.VALID_QUOTAS:
            raise ValidationError(
                f"Invalid quota type. Must be one of: {', '.join(self.VALID_QUOTAS)}.")
        return quota_type

    # ------------------------------------------------------------------ #
    # FARE CALCULATION                                                     #
    # ------------------------------------------------------------------ #

    def _calculate_fare(self, travel_class, quota_type):
        fare = self.BASE_FARES[travel_class]
        if quota_type == "Tatkal":
            fare += self.TATKAL_SURCHARGE
        return fare

    # ------------------------------------------------------------------ #
    # MAIN BOOKING METHOD                                                  #
    # ------------------------------------------------------------------ #

    def book_ticket(self, passenger_id, train_number, travel_class,
                    journey_date_str, quota_type, force_payment_fail=False):
        """
        Full booking flow with all validations.

        Returns:
            dict – booking details on success

        Raises:
            ValidationError  – input / data validation failure
            BookingError     – business rule violation (duplicate, etc.)
            PaymentError     – payment processing failure
        """

        # --- Input validations ---
        passenger_id     = self._validate_passenger_id(passenger_id)
        train_number     = self._validate_train_number(train_number)
        travel_class     = self._validate_class(travel_class)
        journey_date_str = self._validate_journey_date(journey_date_str)
        quota_type       = self._validate_quota(quota_type)

        # --- Database validations ---
        passenger = self.ticket.get_passenger(passenger_id)
        if not passenger:
            raise ValidationError(
                f"Passenger with ID '{passenger_id}' not found in the system.")

        train = self.ticket.get_train(train_number)
        if not train:
            raise ValidationError(
                f"Train with number '{train_number}' not found in the system.")

        # --- Duplicate booking check ---
        if self.ticket.check_duplicate_booking(
                passenger_id, train_number, journey_date_str):
            raise BookingError(
                f"Duplicate booking: Passenger '{passenger_id}' already has a "
                f"booking on train {train_number} for {journey_date_str}.")

        # --- Fare ---
        fare = self._calculate_fare(travel_class, quota_type)

        # --- Seat availability branch ---
        if self.ticket.check_seat_availability(train_number):
            # Payment first
            self.payment_controller.process_payment(
                fare, force_fail=force_payment_fail)   # raises PaymentError on failure

            # Generate PNR & seat
            pnr_number  = "PNR" + uuid.uuid4().hex[:9].upper()
            seat_number = self.ticket._next_seat_number(train_number)

            # Persist
            self.ticket.reduce_seat_count(train_number)
            booking_id = self.ticket.save_booking(
                passenger_id, train_number, travel_class, journey_date_str,
                quota_type, seat_number, pnr_number, "Paid", "Confirmed")
            self.ticket.save_payment(booking_id, fare, "Success")

        else:
            # Waitlist – no payment required
            booking_id = self.ticket.add_to_waitlist(
                passenger_id, train_number, travel_class,
                journey_date_str, quota_type)

        details = self.ticket.get_booking_details(booking_id)
        details["fare"] = fare
        return details
