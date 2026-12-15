# CineBook — Movie Ticket Booking

Simple full-stack app for the DBMS AAT schema (`MovieTicketBooking`).

- **Frontend:** HTML, CSS, JavaScript
- **Backend:** Flask
- **Database:** same tables, views, and relationships as `schema.sql`

MySQL is not required to run this locally. The app uses SQLite with the same design so you can start it in one command. Import `schema.sql` into MySQL 8 if you need to show the original DBMS implementation.

## Run

```bash
cd MovieTicketBooking
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000).

## Demo login

- Name: `Test`
- Email: `test@email.com`
- Password: `demo123`

Also: `asha@email.com` and `rohan@email.com` (same password).

## What you can do

1. Browse movies, genres, and average ratings (`Movie_Rating_View`)
2. See theatre shows and derived end times (`Show_Schedule_View`)
3. Pick seats and book tickets
4. Confirm payment and view booking totals (`Booking_Total_View`)
5. Leave or update a review (one per user per movie)

Seat prices: Gold ₹250, Silver ₹180, Regular ₹150.
