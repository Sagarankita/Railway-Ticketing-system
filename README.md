# 🚆 Railway Ticket Booking System

Python + SQLite · Three-Layer Architecture · Five Objects

---

## 🚀 How to Run

### Interactive Booking
```bash
python3 ticket_form.py
```

### Run All Tests (30 cases)
```bash
python3 test_runner.py
```

> No dependencies needed — standard library only (`sqlite3`, `uuid`, `re`, `datetime`)

---

## 📁 Files

| File | Purpose |
|---|---|
| `database.py` | DB setup & reset |
| `ticket.py` | Entity — all DB reads/writes |
| `booking_agent.py` | Entity — agent ID & name |
| `payment_controller.py` | Control — payment (supports `force_fail`) |
| `ticket_controller.py` | Control — all business rules |
| `ticket_form.py` | UI Boundary — sole user-facing object |
| `test_runner.py` | 15 Black-Box + 15 White-Box tests |
| `railway.db` | SQLite DB (auto-created on first run) |

---

## 🏗️ Architecture

```
TicketForm  (Boundary)
    │
    ├──► TicketController  (Control)
    │         │
    │         ├──► PaymentController  (Control)
    │         └──► Ticket  (Entity)
    └──► BookingAgent  (Entity)
```

---

## 💰 Fares

| Class | General | Tatkal (+₹300) |
|---|---|---|
| Sleeper | ₹500 | ₹800 |
| AC | ₹1000 | ₹1300 |
| First Class | ₹1500 | ₹1800 |

---

## 🌱 Seed Data

| Passengers | Trains |
|---|---|
| P001 — Aadit | 12345 Rajdhani — 5 seats available |
| P002 — Rohan | 67890 Shatabdi — 0 seats (waitlist test) |

---

## ✅ Validation Rules

- Passenger ID: non-empty, 3–15 alphanumeric chars, must exist in DB
- Train Number: non-empty, digits only, must exist in DB
- Class: `Sleeper` / `AC` / `First Class`
- Date: `YYYY-MM-DD`, must be future (not today), max 120 days ahead
- Quota: `General` / `Tatkal`
- No duplicate bookings (same passenger + train + date)
- 0 seats → Waitlist (no payment); seats available → payment → Confirmed

---

## 🧪 Test Output Legend

| Tag | Meaning |
|---|---|
| `PASS` | Outcome matched expectation |
| `UNEXPECTED` | Expected pass but got error, or expected fail but succeeded |
| `FAIL` | Unhandled internal exception |
