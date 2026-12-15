from datetime import datetime

from flask import Flask, g, jsonify, request, send_from_directory, session

from db import get_connection, hash_password, init_db

app = Flask(__name__, static_folder="static", static_url_path="")
app.secret_key = "movie-ticket-booking-aat"

SEAT_PRICES = {"Gold": 250.0, "Silver": 180.0, "Regular": 150.0}


def db():
    if "db" not in g:
        g.db = get_connection()
    return g.db


@app.teardown_appcontext
def close_db(_error):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def rows_to_dicts(rows):
    return [dict(row) for row in rows]


def current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    row = db().execute(
        """
        SELECT
            U.User_ID,
            U.First_Name,
            U.Last_Name,
            U.Email,
            U.Date_of_Birth,
            A.Age
        FROM Users U
        JOIN User_Age_View A ON U.User_ID = A.User_ID
        WHERE U.User_ID = ?
        """,
        (user_id,),
    ).fetchone()
    return dict(row) if row else None


def login_required():
    user = current_user()
    if not user:
        return None, (jsonify({"error": "Please log in first."}), 401)
    return user, None


@app.get("/")
def index():
    return send_from_directory(app.static_folder, "index.html") # type: ignore


@app.post("/api/register")
def register():
    data = request.get_json(silent=True) or {}
    first = (data.get("first_name") or "").strip()
    last = (data.get("last_name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    dob = data.get("date_of_birth") or None
    phone = (data.get("phone") or "").strip()

    if not first or not email or not password:
        return jsonify({"error": "First name, email and password are required."}), 400

    conn = db()
    exists = conn.execute("SELECT 1 FROM Users WHERE Email = ?", (email,)).fetchone()
    if exists:
        return jsonify({"error": "An account with this email already exists."}), 409

    cursor = conn.execute(
        """
        INSERT INTO Users (First_Name, Last_Name, Email, Password, Date_of_Birth)
        VALUES (?, ?, ?, ?, ?)
        """,
        (first, last or None, email, hash_password(password), dob),
    )
    user_id = cursor.lastrowid
    if phone:
        conn.execute(
            "INSERT INTO User_Phone (User_ID, Phone_Number) VALUES (?, ?)",
            (user_id, phone),
        )
    conn.commit()
    session["user_id"] = user_id
    return jsonify({"ok": True, "user": current_user()})


@app.post("/api/login")
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    row = db().execute(
        "SELECT User_ID, Password FROM Users WHERE Email = ?",
        (email,),
    ).fetchone()
    if not row or row["Password"] != hash_password(password):
        return jsonify({"error": "Invalid email or password."}), 401
    session["user_id"] = row["User_ID"]
    return jsonify({"ok": True, "user": current_user()})


@app.post("/api/logout")
def logout():
    session.clear()
    return jsonify({"ok": True})


@app.get("/api/me")
def me():
    user = current_user()
    if not user:
        return jsonify({"user": None})
    phones = db().execute(
        "SELECT Phone_Number FROM User_Phone WHERE User_ID = ?",
        (user["User_ID"],),
    ).fetchall()
    user["phones"] = [p["Phone_Number"] for p in phones]
    return jsonify({"user": user})


@app.get("/api/movies")
def movies():
    rows = db().execute(
        """
        SELECT
            M.Movie_ID,
            M.Movie_Name,
            M.Language,
            M.Duration_Minutes,
            M.Release_Date,
            R.Average_Rating,
            GROUP_CONCAT(G.Genre, ', ') AS Genres
        FROM Movie M
        LEFT JOIN Movie_Rating_View R ON M.Movie_ID = R.Movie_ID
        LEFT JOIN Movie_Genre G ON M.Movie_ID = G.Movie_ID
        GROUP BY M.Movie_ID
        ORDER BY M.Movie_Name
        """
    ).fetchall()
    return jsonify(rows_to_dicts(rows))


@app.get("/api/movies/<int:movie_id>")
def movie_detail(movie_id):
    conn = db()
    movie = conn.execute(
        """
        SELECT
            M.Movie_ID,
            M.Movie_Name,
            M.Language,
            M.Duration_Minutes,
            M.Release_Date,
            R.Average_Rating
        FROM Movie M
        LEFT JOIN Movie_Rating_View R ON M.Movie_ID = R.Movie_ID
        WHERE M.Movie_ID = ?
        """,
        (movie_id,),
    ).fetchone()
    if not movie:
        return jsonify({"error": "Movie not found."}), 404

    genres = conn.execute(
        "SELECT Genre FROM Movie_Genre WHERE Movie_ID = ?",
        (movie_id,),
    ).fetchall()
    reviews = conn.execute(
        """
        SELECT
            RV.Review_ID,
            RV.Rating,
            RV.Comment,
            U.First_Name,
            U.Last_Name
        FROM Review RV
        JOIN Users U ON RV.User_ID = U.User_ID
        WHERE RV.Movie_ID = ?
        ORDER BY RV.Review_ID DESC
        """,
        (movie_id,),
    ).fetchall()
    shows = conn.execute(
        """
        SELECT
            S.Show_ID,
            S.Show_Date,
            S.Start_Time,
            SV.End_Time,
            SC.Screen_Name,
            T.Theatre_Name,
            T.Area,
            T.City
        FROM Movie_Show S
        JOIN Show_Schedule_View SV ON S.Show_ID = SV.Show_ID
        JOIN Screen SC ON S.Screen_ID = SC.Screen_ID
        JOIN Theatre T ON SC.Theatre_ID = T.Theatre_ID
        WHERE S.Movie_ID = ?
        ORDER BY S.Show_Date, S.Start_Time
        """,
        (movie_id,),
    ).fetchall()

    result = dict(movie)
    result["genres"] = [g["Genre"] for g in genres]
    result["reviews"] = rows_to_dicts(reviews)
    result["shows"] = rows_to_dicts(shows)
    return jsonify(result)


@app.get("/api/shows/<int:show_id>/seats")
def show_seats(show_id):
    conn = db()
    show = conn.execute(
        """
        SELECT
            S.Show_ID,
            S.Show_Date,
            S.Start_Time,
            S.Screen_ID,
            M.Movie_Name,
            SC.Screen_Name,
            T.Theatre_Name
        FROM Movie_Show S
        JOIN Movie M ON S.Movie_ID = M.Movie_ID
        JOIN Screen SC ON S.Screen_ID = SC.Screen_ID
        JOIN Theatre T ON SC.Theatre_ID = T.Theatre_ID
        WHERE S.Show_ID = ?
        """,
        (show_id,),
    ).fetchone()
    if not show:
        return jsonify({"error": "Show not found."}), 404

    seats = conn.execute(
        """
        SELECT
            ST.Seat_ID,
            ST.Seat_Number,
            ST.Seat_Type,
            CASE
                WHEN Taken.Seat_ID IS NULL THEN 0
                ELSE 1
            END AS Booked
        FROM Seat ST
        LEFT JOIN (
            SELECT BD.Seat_ID
            FROM Booking_Details BD
            JOIN Booking B ON BD.Booking_ID = B.Booking_ID
            WHERE BD.Show_ID = ?
              AND B.Booking_Status != 'Cancelled'
        ) Taken ON Taken.Seat_ID = ST.Seat_ID
        WHERE ST.Screen_ID = ?
        ORDER BY ST.Seat_Number
        """,
        (show_id, show["Screen_ID"]),
    ).fetchall()

    result = dict(show)
    result["seats"] = rows_to_dicts(seats)
    return jsonify(result)


@app.post("/api/bookings")
def create_booking():
    user, error = login_required()
    if error:
        return error

    data = request.get_json(silent=True) or {}
    show_id = data.get("show_id")
    seat_ids = data.get("seat_ids") or []
    method = (data.get("payment_method") or "UPI").strip()

    if not show_id or not seat_ids:
        return jsonify({"error": "Select a show and at least one seat."}), 400

    conn = db()
    show = conn.execute(
        "SELECT Show_ID, Screen_ID FROM Movie_Show WHERE Show_ID = ?",
        (show_id,),
    ).fetchone()
    if not show:
        return jsonify({"error": "Show not found."}), 404

    placeholders = ",".join("?" * len(seat_ids))
    seats = conn.execute(
        f"""
        SELECT Seat_ID, Seat_Type, Screen_ID
        FROM Seat
        WHERE Seat_ID IN ({placeholders})
        """,
        seat_ids,
    ).fetchall()
    if len(seats) != len(set(seat_ids)):
        return jsonify({"error": "One or more seats are invalid."}), 400
    if any(seat["Screen_ID"] != show["Screen_ID"] for seat in seats):
        return jsonify({"error": "Seats do not belong to this screen."}), 400

    taken = conn.execute(
        f"""
        SELECT BD.Seat_ID
        FROM Booking_Details BD
        JOIN Booking B ON BD.Booking_ID = B.Booking_ID
        WHERE BD.Show_ID = ?
          AND BD.Seat_ID IN ({placeholders})
          AND B.Booking_Status != 'Cancelled'
        """,
        [show_id, *seat_ids],
    ).fetchall()
    if taken:
        return jsonify({"error": "Some selected seats are already booked."}), 409

    cursor = conn.execute(
        """
        INSERT INTO Booking (User_ID, Show_ID, Booking_Date, Booking_Status)
        VALUES (?, ?, ?, 'Pending')
        """,
        (user["User_ID"], show_id, datetime.now().isoformat(timespec="seconds")), # type: ignore
    )
    booking_id = cursor.lastrowid
    total = 0.0
    for seat in seats:
        price = SEAT_PRICES.get(seat["Seat_Type"], 150.0)
        total += price
        conn.execute(
            """
            INSERT INTO Booking_Details (Booking_ID, Show_ID, Seat_ID, Ticket_Price)
            VALUES (?, ?, ?, ?)
            """,
            (booking_id, show_id, seat["Seat_ID"], price),
        )

    conn.execute(
        """
        INSERT INTO Payment (Booking_ID, Amount, Payment_Method, Payment_Status)
        VALUES (?, ?, ?, 'Successful')
        """,
        (booking_id, total, method),
    )
    conn.execute(
        "UPDATE Booking SET Booking_Status = 'Confirmed' WHERE Booking_ID = ?",
        (booking_id,),
    )
    conn.commit()
    return jsonify({"ok": True, "booking_id": booking_id, "total": total})


@app.get("/api/bookings")
def list_bookings():
    user, error = login_required()
    if error:
        return error

    rows = db().execute(
        """
        SELECT
            B.Booking_ID,
            B.Booking_Date,
            B.Booking_Status,
            T.Total_Amount,
            M.Movie_Name,
            S.Show_Date,
            S.Start_Time,
            SC.Screen_Name,
            TH.Theatre_Name,
            P.Payment_Method,
            P.Payment_Status,
            GROUP_CONCAT(ST.Seat_Number, ', ') AS Seats
        FROM Booking B
        JOIN Booking_Total_View T ON B.Booking_ID = T.Booking_ID
        JOIN Movie_Show S ON B.Show_ID = S.Show_ID
        JOIN Movie M ON S.Movie_ID = M.Movie_ID
        JOIN Screen SC ON S.Screen_ID = SC.Screen_ID
        JOIN Theatre TH ON SC.Theatre_ID = TH.Theatre_ID
        LEFT JOIN Payment P ON P.Booking_ID = B.Booking_ID
        LEFT JOIN Booking_Details BD ON BD.Booking_ID = B.Booking_ID
        LEFT JOIN Seat ST ON BD.Seat_ID = ST.Seat_ID
        WHERE B.User_ID = ?
        GROUP BY B.Booking_ID
        ORDER BY B.Booking_ID DESC
        """,
        (user["User_ID"],), # type: ignore
    ).fetchall()
    return jsonify(rows_to_dicts(rows))


@app.post("/api/reviews")
def add_review():
    user, error = login_required()
    if error:
        return error

    data = request.get_json(silent=True) or {}
    movie_id = data.get("movie_id")
    try:
        rating = float(data.get("rating")) # type: ignore
    except (TypeError, ValueError):
        return jsonify({"error": "Rating must be a number between 1 and 5."}), 400
    comment = (data.get("comment") or "").strip()

    if not movie_id or not 1 <= rating <= 5:
        return jsonify({"error": "Movie and a rating from 1 to 5 are required."}), 400

    conn = db()
    movie = conn.execute("SELECT 1 FROM Movie WHERE Movie_ID = ?", (movie_id,)).fetchone()
    if not movie:
        return jsonify({"error": "Movie not found."}), 404

    existing = conn.execute(
        "SELECT Review_ID FROM Review WHERE User_ID = ? AND Movie_ID = ?",
        (user["User_ID"], movie_id), # type: ignore
    ).fetchone()
    if existing:
        conn.execute(
            "UPDATE Review SET Rating = ?, Comment = ? WHERE Review_ID = ?",
            (rating, comment or None, existing["Review_ID"]),
        )
    else:
        conn.execute(
            """
            INSERT INTO Review (User_ID, Movie_ID, Rating, Comment)
            VALUES (?, ?, ?, ?)
            """,
            (user["User_ID"], movie_id, rating, comment or None), # type: ignore
        )
    conn.commit()
    return jsonify({"ok": True})


if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=5000)
