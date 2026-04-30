"""
Railway Ticket Booking — Test Runner
  15 Black-Box  (ECP + BVA)
  15 White-Box  (Statement + Branch Coverage)

Output: tabular format — TC ID | Description | Input | Expected | Real Output | Result
Nothing is hardcoded; all dates are computed dynamically from today.
"""

from datetime import date, timedelta

from database import reset_database, get_connection
from ticket_controller import TicketController, ValidationError, BookingError
from payment_controller import PaymentError

# ─────────────────────────────────────────────────────────────────────────────
# Dynamic date helpers — computed fresh at import time from today's date
# ─────────────────────────────────────────────────────────────────────────────

def _d(offset: int) -> str:
    """Return YYYY-MM-DD string for today + offset days."""
    return str(date.today() + timedelta(days=offset))


# ─────────────────────────────────────────────────────────────────────────────
# DB helpers
# ─────────────────────────────────────────────────────────────────────────────

def _add_passenger(pid: str, name: str) -> None:
    conn = get_connection()
    conn.execute("INSERT OR IGNORE INTO passengers VALUES (?, ?)", (pid, name))
    conn.commit()
    conn.close()


# ─────────────────────────────────────────────────────────────────────────────
# Result collector
# ─────────────────────────────────────────────────────────────────────────────

_results: list[dict] = []   # filled by run()


# ─────────────────────────────────────────────────────────────────────────────
# run() — reusable test helper
# ─────────────────────────────────────────────────────────────────────────────

def run(test_id: str,
        description: str,
        passenger_id: str,
        train_number: str,
        travel_class: str,
        journey_date: str,
        quota_type: str,
        expected_output: str,
        expect_pass: bool,
        force_payment_fail: bool = False) -> None:
    """
    Execute one test case, collect the result, store for tabular display.

    PASS       — outcome matches expectation
    UNEXPECTED — expected pass but error raised, OR expected fail but succeeded
    FAIL       — unhandled / infrastructure exception
    """
    ctrl = TicketController()

    # Build a compact input string (nothing hardcoded — values come from args)
    inputs = (
        f"ID={passenger_id or repr('')}, "
        f"Train={train_number}, "
        f"Class={travel_class}, "
        f"Date={journey_date}, "
        f"Quota={quota_type}"
        + (", PayFail=Y" if force_payment_fail else "")
    )

    real_output = ""
    result_tag  = ""

    try:
        booking = ctrl.book_ticket(
            passenger_id, train_number, travel_class,
            journey_date, quota_type,
            force_payment_fail=force_payment_fail
        )
        # Booking returned successfully
        status = booking.get("booking_status", "?")
        seat   = booking.get("seat_number",   "?")
        fare   = booking.get("fare",           "?")
        real_output = f"Status={status}, Seat={seat}, Fare=Rs.{fare}"

        if expect_pass:
            result_tag = "PASS"
        else:
            result_tag = "UNEXPECTED"

    except (ValidationError, BookingError, PaymentError) as exc:
        real_output = f"Error: {exc}"
        if not expect_pass:
            result_tag = "PASS"
        else:
            result_tag = "UNEXPECTED"

    except Exception as exc:
        real_output = f"InternalError: {exc}"
        result_tag  = "FAIL"

    _results.append({
        "id":          test_id,
        "description": description,
        "input":       inputs,
        "expected":    expected_output,
        "real":        real_output,
        "result":      result_tag,
    })


# ─────────────────────────────────────────────────────────────────────────────
# ANSI colour helpers
# ─────────────────────────────────────────────────────────────────────────────

GREEN  = "\033[92m"
RED    = "\033[91m"
YELLOW = "\033[93m"
CYAN   = "\033[96m"
BOLD   = "\033[1m"
RESET  = "\033[0m"

def _colour(text: str, tag: str) -> str:
    if tag == "PASS":
        return f"{GREEN}{BOLD}{text}{RESET}"
    if tag in ("FAIL", "UNEXPECTED"):
        return f"{RED}{BOLD}{text}{RESET}"
    return text


# ─────────────────────────────────────────────────────────────────────────────
# Table printer  — flat style matching reference screenshot
# ─────────────────────────────────────────────────────────────────────────────

def _print_table(rows: list[dict], title: str) -> None:
    """
    Print test results in the flat dash-separator style:

    ======= TITLE =======
    TC ID   Scenario   Input   Expected Output   Actual Output   Pass/Fail
    -----------------------------------------------------------------------
    BB01    ...        ...     ...               ...             PASS
    -----------------------------------------------------------------------
    """
    # Column widths (characters, excluding padding)
    W = {
        "id":          6,
        "description": 34,
        "input":       40,
        "expected":    30,
        "real":        36,
        "result":      10,
    }
    LABELS = ["TC ID", "Scenario", "Input",
              "Expected Output", "Actual Output", "Pass/Fail"]
    keys   = list(W.keys())

    total = sum(W[k] + 2 for k in keys) + len(keys) - 1

    def dash_line():
        return "-" * total

    def fmt_row(values: list[str], colour_tag: str = "") -> str:
        cells = []
        for i, k in enumerate(keys):
            v = str(values[i])
            if len(v) > W[k]:
                v = v[:W[k] - 2] + ".."
            cells.append(f"{v:<{W[k]}}")
        line = "  ".join(cells)
        if colour_tag:
            # Only colour the last cell (Pass/Fail column)
            parts = cells[:-1]
            last  = _colour(f"{values[-1]:<{W['result']}}", colour_tag)
            line  = "  ".join(parts) + "  " + last
        return line

    # ── header ──
    print()
    eq = "=" * ((total - len(title) - 2) // 2)
    print(f"{CYAN}{BOLD}{eq}  {title}  {eq}{RESET}")
    print(dash_line())
    print(BOLD + fmt_row(LABELS) + RESET)
    print(dash_line())

    # ── data rows ──
    for r in rows:
        vals = [
            r["id"],
            r["description"],
            r["input"],
            r["expected"],
            r["real"],
            r["result"],
        ]
        print(fmt_row(vals, colour_tag=r["result"]))
        print(dash_line())
    print()


# ─────────────────────────────────────────────────────────────────────────────
# BLACK-BOX TEST CASES  (15)
# ─────────────────────────────────────────────────────────────────────────────

def _define_blackbox_tests() -> list[tuple]:
    """
    Return list of run() argument tuples.
    All dates computed dynamically — zero hardcoding.
    """
    tomorrow   = _d(1)
    yesterday  = _d(-1)
    today      = _d(0)
    max_date   = _d(120)
    over_max   = _d(121)

    return [
        # (id, description, pid, train, cls, date, quota, expected_desc, expect_pass, force_fail)
        ("BB01",
         "Valid booking — all inputs correct",
         "P001", "12345", "Sleeper", tomorrow, "General",
         "Booking Confirmed, PNR generated",
         True, False),

        ("BB02",
         "Empty passenger ID",
         "", "12345", "Sleeper", tomorrow, "General",
         "Error: Passenger ID cannot be empty",
         False, False),

        ("BB03",
         "Passenger ID not in DB",
         "P999", "12345", "Sleeper", tomorrow, "General",
         "Error: Passenger not found",
         False, False),

        ("BB04",
         "Train number not in DB",
         "P001", "99999", "Sleeper", tomorrow, "General",
         "Error: Train not found",
         False, False),

        ("BB05",
         "Invalid travel class name",
         "P001", "12345", "XYZ", tomorrow, "General",
         "Error: Invalid class type",
         False, False),

        ("BB06",
         "Journey date = today (boundary, not allowed)",
         "P001", "12345", "Sleeper", today, "General",
         "Error: Date must be future",
         False, False),

        ("BB07",
         "Journey date = yesterday (past date)",
         "P001", "12345", "Sleeper", yesterday, "General",
         "Error: Journey date in the past",
         False, False),

        ("BB08",
         "Journey date = today+120 (max boundary, allowed)",
         "P001", "12345", "Sleeper", max_date, "General",
         "Booking Confirmed, max-date PNR",
         True, False),

        ("BB09",
         "Journey date = today+121 (beyond max, not allowed)",
         "P001", "12345", "Sleeper", over_max, "General",
         "Error: Exceeds 120-day window",
         False, False),

        ("BB10",
         "Journey date in wrong format",
         "P001", "12345", "Sleeper", "32-13-2025", "General",
         "Error: Invalid date format",
         False, False),

        ("BB11",
         "Train 67890 has 0 seats — waitlist triggered",
         "P001", "67890", "Sleeper", _d(2), "General",
         "Waitlist ticket issued with WL number",
         True, False),

        ("BB12",
         "Duplicate booking same passenger+train+date",
         "P001", "12345", "Sleeper", tomorrow, "General",
         "Error: Duplicate booking not allowed",
         False, False),

        ("BB13",
         "Valid Tatkal booking — surcharge applied",
         "P002", "12345", "Sleeper", _d(3), "Tatkal",
         "Confirmed, Fare=Rs.800 (500+300)",
         True, False),

        ("BB14",
         "Payment forced to fail — booking not saved",
         "P002", "12345", "AC", _d(4), "General",
         "Error: Payment processing failed",
         False, True),

        ("BB15",
         "Second passenger same train+date — should pass",
         "P002", "12345", "AC", tomorrow, "General",
         "Booking Confirmed for P002",
         True, False),
    ]


# ─────────────────────────────────────────────────────────────────────────────
# WHITE-BOX TEST CASES  (15)
# ─────────────────────────────────────────────────────────────────────────────

def _define_whitebox_tests() -> list[tuple]:
    """
    Return list of run() argument tuples.
    Covers every statement and branch in book_ticket().
    Extra 15-char passenger added to DB before this suite runs.
    """
    tomorrow = _d(1)
    today    = _d(0)

    # 15-char alphanumeric passenger ID (added to DB in WB setup)
    long_pid = "PTEST123456789A"

    return [
        ("WB01",
         "Happy path — all statements execute",
         "P001", "12345", "Sleeper", tomorrow, "General",
         "Confirmed, PNR + seat returned",
         True, False),

        ("WB02",
         "Branch: passenger_id empty — fails at 1st check",
         "", "12345", "Sleeper", tomorrow, "General",
         "Error: Passenger ID cannot be empty",
         False, False),

        ("WB03",
         "Branch: passenger_id length < 3 (min-1)",
         "P0", "12345", "Sleeper", tomorrow, "General",
         "Error: ID must be >= 3 chars",
         False, False),

        ("WB04",
         "Branch: passenger_id length = 15 (max boundary) passes",
         long_pid, "12345", "Sleeper", _d(2), "General",
         "Confirmed — 15-char ID accepted",
         True, False),

        ("WB05",
         "Branch: train_number non-numeric — fails numeric check",
         "P001", "ABC", "Sleeper", tomorrow, "General",
         "Error: Train number must be numeric",
         False, False),

        ("WB06",
         "Branch: journey_date == today — fails date check",
         "P001", "12345", "Sleeper", today, "General",
         "Error: Date not in future",
         False, False),

        ("WB07",
         "Branch: journey_date == tomorrow (min valid) passes",
         "P002", "12345", "Sleeper", tomorrow, "General",
         "Confirmed — tomorrow is valid",
         True, False),

        ("WB08",
         "Branch: journey_date == today+120 (max valid) passes",
         "P001", "12345", "AC", _d(120), "General",
         "Confirmed — day-120 accepted",
         True, False),

        ("WB09",
         "Branch: journey_date == today+121 exceeds max",
         "P001", "12345", "Sleeper", _d(121), "General",
         "Error: Exceeds 120-day window",
         False, False),

        ("WB10",
         "Branch: invalid class — class validation branch",
         "P001", "12345", "Economy", _d(5), "General",
         "Error: Invalid class type",
         False, False),

        ("WB11",
         "Branch: passenger not found in DB",
         "P999", "12345", "Sleeper", _d(5), "General",
         "Error: Passenger not found",
         False, False),

        ("WB12",
         "Branch: train not found in DB",
         "P001", "99999", "Sleeper", _d(5), "General",
         "Error: Train not found",
         False, False),

        ("WB13",
         "Branch: duplicate booking detected",
         "P001", "12345", "Sleeper", tomorrow, "General",
         "Error: Duplicate booking",
         False, False),

        ("WB14",
         "Branch: seats > 0 — confirmed booking branch",
         "P002", "12345", "First Class", _d(3), "General",
         "Confirmed — seat decremented, PNR set",
         True, False),

        ("WB15",
         "Branch: seats == 0 — waitlist branch (Tatkal)",
         "P001", "67890", "Sleeper", _d(4), "Tatkal",
         "Waitlist, Fare=Rs.800 (500+300)",
         True, False),
    ]


# ─────────────────────────────────────────────────────────────────────────────
# Test suite runners
# ─────────────────────────────────────────────────────────────────────────────

def run_blackbox_tests() -> list[dict]:
    reset_database()
    bb_results: list[dict] = []
    for args in _define_blackbox_tests():
        tid, desc, pid, trn, cls, dt, qt, exp_desc, exp_pass, ffail = args
        _results.clear()
        run(tid, desc, pid, trn, cls, dt, qt, exp_desc, exp_pass, ffail)
        bb_results.append(_results[-1].copy())
    return bb_results


def run_whitebox_tests() -> list[dict]:
    reset_database()
    # Add the 15-character passenger required for WB04 boundary test
    _add_passenger("PTEST123456789A", "TestPassenger15")
    wb_results: list[dict] = []
    for args in _define_whitebox_tests():
        tid, desc, pid, trn, cls, dt, qt, exp_desc, exp_pass, ffail = args
        _results.clear()
        run(tid, desc, pid, trn, cls, dt, qt, exp_desc, exp_pass, ffail)
        wb_results.append(_results[-1].copy())
    return wb_results


# ─────────────────────────────────────────────────────────────────────────────
# ENTRY POINT
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print(f"\n  Railway Ticket Booking — Test Suite   |  Run date: {date.today()}")

    bb = run_blackbox_tests()
    _print_table(bb, "BLACK-BOX TEST RESULTS  (Equivalence Class Partitioning + BVA)  — 15 cases")

    wb = run_whitebox_tests()
    _print_table(wb, "WHITE-BOX TEST RESULTS  — 15 cases")

    all_rows = bb + wb
    total  = len(all_rows)
    passed = sum(1 for r in all_rows if r["result"] == "PASS")
    failed = total - passed

    print(f"  SUMMARY:  {total} tests  |  {passed} PASS  |  {failed} FAIL/UNEXPECTED\n")
