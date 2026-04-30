from booking_agent import BookingAgent
from ticket_controller import TicketController, ValidationError, BookingError
from payment_controller import PaymentError


class TicketForm:
    """
    UI Boundary object — the ONLY object that talks to the user.
    Collects inputs, passes them to TicketController, displays results.
    """

    def __init__(self):
        self.controller = TicketController()
        self.agent      = BookingAgent()

    # ------------------------------------------------------------------ #
    # DISPLAY HELPERS                                                      #
    # ------------------------------------------------------------------ #

    def _print_heading(self):
        agent = self.agent.get_agent_details()
        print("\n" + "=" * 60)
        print("        RAILWAY TICKET BOOKING SYSTEM")
        print("=" * 60)
        print(f"  Agent : {agent['agent_name']}  (ID: {agent['agent_id']})")
        print("=" * 60)

    def _display_success(self, details):
        print("\n" + "=" * 60)
        status = details["booking_status"]
        if status == "Confirmed":
            print("  ✅  BOOKING CONFIRMED!")
        else:
            print("  ⏳  BOOKING WAITLISTED!")
        print("=" * 60)
        print(f"  PNR Number     : {details['pnr_number']}")
        print(f"  Seat / WL No.  : {details['seat_number']}")
        print(f"  Fare           : Rs. {details['fare']}")
        print(f"  Booking Status : {details['booking_status']}")
        print(f"  Train          : {details['train_name']} ({details['train_number']})")
        print(f"  Passenger      : {details['passenger_name']} ({details['passenger_id']})")
        print(f"  Class          : {details['class']}")
        print(f"  Journey Date   : {details['journey_date']}")
        print(f"  Quota          : {details['quota_type']}")
        print("=" * 60)

    def _display_error(self, message):
        print(f"\n  ❌  ERROR: {message}")

    # ------------------------------------------------------------------ #
    # INPUT COLLECTION                                                     #
    # ------------------------------------------------------------------ #

    def _get_input(self, prompt):
        return input(f"  {prompt}").strip()

    # ------------------------------------------------------------------ #
    # MAIN RUN LOOP                                                        #
    # ------------------------------------------------------------------ #

    def run(self):
        self._print_heading()

        passenger_id  = self._get_input("Enter Passenger ID            : ")
        train_number  = self._get_input("Enter Train Number             : ")
        print("  Travel Classes: Sleeper | AC | First Class")
        travel_class  = self._get_input("Enter Travel Class             : ")
        journey_date  = self._get_input("Enter Journey Date (YYYY-MM-DD): ")
        print("  Quota Types  : General | Tatkal")
        quota_type    = self._get_input("Enter Quota Type               : ")

        try:
            result = self.controller.book_ticket(
                passenger_id, train_number, travel_class,
                journey_date, quota_type)
            self._display_success(result)

        except (ValidationError, BookingError) as e:
            self._display_error(str(e))

        except PaymentError as e:
            self._display_error(f"Payment Failed — {e}")

        except Exception as e:
            self._display_error(f"Unexpected error: {e}")


# ------------------------------------------------------------------ #
# ENTRY POINT                                                          #
# ------------------------------------------------------------------ #

if __name__ == "__main__":
    form = TicketForm()
    form.run()
