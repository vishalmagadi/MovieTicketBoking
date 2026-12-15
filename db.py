import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "movie_ticket.db"

SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS Users (
    User_ID INTEGER PRIMARY KEY AUTOINCREMENT,
    First_Name VARCHAR(50) NOT NULL,
    Last_Name VARCHAR(50),
    Email VARCHAR(100) UNIQUE NOT NULL,
    Password VARCHAR(255) NOT NULL,
    Date_of_Birth DATE
);

CREATE TABLE IF NOT EXISTS User_Phone (
    User_ID INTEGER,
    Phone_Number VARCHAR(15),
    PRIMARY KEY (User_ID, Phone_Number),
    FOREIGN KEY (User_ID) REFERENCES Users(User_ID) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS Movie (
    Movie_ID INTEGER PRIMARY KEY AUTOINCREMENT,
    Movie_Name VARCHAR(100) NOT NULL,
    Language VARCHAR(50),
    Duration_Minutes INTEGER,
    Release_Date DATE
);

CREATE TABLE IF NOT EXISTS Movie_Genre (
    Movie_ID INTEGER,
    Genre VARCHAR(50),
    PRIMARY KEY (Movie_ID, Genre),
    FOREIGN KEY (Movie_ID) REFERENCES Movie(Movie_ID) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS Theatre (
    Theatre_ID INTEGER PRIMARY KEY AUTOINCREMENT,
    Theatre_Name VARCHAR(100) NOT NULL,
    Street VARCHAR(100),
    Area VARCHAR(100),
    City VARCHAR(50),
    PIN_Code VARCHAR(10)
);

CREATE TABLE IF NOT EXISTS Screen (
    Screen_ID INTEGER PRIMARY KEY AUTOINCREMENT,
    Screen_Name VARCHAR(50),
    Theatre_ID INTEGER NOT NULL,
    FOREIGN KEY (Theatre_ID) REFERENCES Theatre(Theatre_ID)
);

CREATE TABLE IF NOT EXISTS Seat (
    Seat_ID INTEGER PRIMARY KEY AUTOINCREMENT,
    Seat_Number VARCHAR(10) NOT NULL,
    Seat_Type VARCHAR(30),
    Screen_ID INTEGER NOT NULL,
    FOREIGN KEY (Screen_ID) REFERENCES Screen(Screen_ID),
    UNIQUE (Screen_ID, Seat_Number)
);

CREATE TABLE IF NOT EXISTS Movie_Show (
    Show_ID INTEGER PRIMARY KEY AUTOINCREMENT,
    Movie_ID INTEGER NOT NULL,
    Screen_ID INTEGER NOT NULL,
    Show_Date DATE NOT NULL,
    Start_Time TIME NOT NULL,
    FOREIGN KEY (Movie_ID) REFERENCES Movie(Movie_ID),
    FOREIGN KEY (Screen_ID) REFERENCES Screen(Screen_ID)
);

CREATE TABLE IF NOT EXISTS Booking (
    Booking_ID INTEGER PRIMARY KEY AUTOINCREMENT,
    User_ID INTEGER NOT NULL,
    Show_ID INTEGER NOT NULL,
    Booking_Date DATETIME DEFAULT CURRENT_TIMESTAMP,
    Booking_Status VARCHAR(20) DEFAULT 'Pending',
    FOREIGN KEY (User_ID) REFERENCES Users(User_ID),
    FOREIGN KEY (Show_ID) REFERENCES Movie_Show(Show_ID),
    UNIQUE (Booking_ID, Show_ID),
    CHECK (Booking_Status IN ('Pending', 'Confirmed', 'Cancelled'))
);

CREATE TABLE IF NOT EXISTS Booking_Details (
    Booking_Detail_ID INTEGER PRIMARY KEY AUTOINCREMENT,
    Booking_ID INTEGER NOT NULL,
    Show_ID INTEGER NOT NULL,
    Seat_ID INTEGER NOT NULL,
    Ticket_Price DECIMAL(10,2) NOT NULL,
    FOREIGN KEY (Booking_ID, Show_ID) REFERENCES Booking(Booking_ID, Show_ID),
    FOREIGN KEY (Seat_ID) REFERENCES Seat(Seat_ID),
    UNIQUE (Show_ID, Seat_ID),
    CHECK (Ticket_Price >= 0)
);

CREATE TABLE IF NOT EXISTS Payment (
    Payment_ID INTEGER PRIMARY KEY AUTOINCREMENT,
    Booking_ID INTEGER NOT NULL,
    Payment_Date DATETIME DEFAULT CURRENT_TIMESTAMP,
    Amount DECIMAL(10,2) NOT NULL,
    Payment_Method VARCHAR(30),
    Payment_Status VARCHAR(20),
    FOREIGN KEY (Booking_ID) REFERENCES Booking(Booking_ID),
    CHECK (Amount >= 0),
    CHECK (Payment_Status IN ('Pending', 'Successful', 'Failed', 'Refunded'))
);

CREATE TABLE IF NOT EXISTS Review (
    Review_ID INTEGER PRIMARY KEY AUTOINCREMENT,
    User_ID INTEGER NOT NULL,
    Movie_ID INTEGER NOT NULL,
    Rating DECIMAL(2,1),
    Comment VARCHAR(500),
    FOREIGN KEY (User_ID) REFERENCES Users(User_ID),
    FOREIGN KEY (Movie_ID) REFERENCES Movie(Movie_ID),
    UNIQUE (User_ID, Movie_ID),
    CHECK (Rating BETWEEN 1 AND 5)
);

CREATE VIEW IF NOT EXISTS User_Age_View AS
SELECT
    User_ID,
    First_Name,
    Last_Name,
    Date_of_Birth,
    CAST((julianday('now') - julianday(Date_of_Birth)) / 365.25 AS INTEGER) AS Age
FROM Users;

CREATE VIEW IF NOT EXISTS Movie_Rating_View AS
SELECT
    M.Movie_ID,
    M.Movie_Name,
    ROUND(AVG(R.Rating), 2) AS Average_Rating
FROM Movie M
LEFT JOIN Review R ON M.Movie_ID = R.Movie_ID
GROUP BY M.Movie_ID, M.Movie_Name;

CREATE VIEW IF NOT EXISTS Booking_Total_View AS
SELECT
    B.Booking_ID,
    B.User_ID,
    B.Show_ID,
    COALESCE(SUM(BD.Ticket_Price), 0) AS Total_Amount
FROM Booking B
LEFT JOIN Booking_Details BD ON B.Booking_ID = BD.Booking_ID
GROUP BY B.Booking_ID, B.User_ID, B.Show_ID;

CREATE VIEW IF NOT EXISTS Show_Schedule_View AS
SELECT
    S.Show_ID,
    M.Movie_Name,
    S.Show_Date,
    S.Start_Time,
    time(S.Show_Date || ' ' || S.Start_Time, '+' || M.Duration_Minutes || ' minutes') AS End_Time
FROM Movie_Show S
JOIN Movie M ON S.Movie_ID = M.Movie_ID;
"""


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def hash_password(password: str) -> str:
    import hashlib

    return hashlib.sha256(password.encode()).hexdigest()


def seed(conn: sqlite3.Connection) -> None:
    if conn.execute("SELECT COUNT(*) FROM Movie").fetchone()[0] > 0:
        return

    users = [
        ("Test", None, "test@email.com", hash_password("demo123"), "2002-05-15"),
        ("Asha", "Rao", "asha@email.com", hash_password("demo123"), "2001-11-02"),
        ("Rohan", "Mehta", "rohan@email.com", hash_password("demo123"), "1999-08-21"),
    ]
    conn.executemany(
        """
        INSERT INTO Users (First_Name, Last_Name, Email, Password, Date_of_Birth)
        VALUES (?, ?, ?, ?, ?)
        """,
        users,
    )
    conn.executemany(
        "INSERT INTO User_Phone (User_ID, Phone_Number) VALUES (?, ?)",
        [(1, "9876543210"), (1, "9123456780"), (2, "9988776655"), (3, "9000011122")],
    )

    movies = [
        ("Inception", "English", 148, "2010-07-16"),
        ("Dune", "English", 155, "2021-10-22"),
        ("12th Fail", "Hindi", 147, "2023-10-27"),
        ("Jawan", "Hindi", 169, "2023-09-07"),
        ("Spider-Man: No Way Home", "English", 148, "2021-12-17"),
    ]
    conn.executemany(
        """
        INSERT INTO Movie (Movie_Name, Language, Duration_Minutes, Release_Date)
        VALUES (?, ?, ?, ?)
        """,
        movies,
    )
    conn.executemany(
        "INSERT INTO Movie_Genre (Movie_ID, Genre) VALUES (?, ?)",
        [
            (1, "Sci-Fi"),
            (1, "Thriller"),
            (2, "Sci-Fi"),
            (2, "Adventure"),
            (3, "Drama"),
            (4, "Action"),
            (4, "Thriller"),
            (5, "Action"),
            (5, "Adventure"),
        ],
    )

    theatres = [
        ("PVR Phoenix", "42 MG Road", "Ashok Nagar", "Bengaluru", "560001"),
        ("INOX Mantri Square", "1 Malleswaram", "Malleshwaram", "Bengaluru", "560003"),
    ]
    conn.executemany(
        """
        INSERT INTO Theatre (Theatre_Name, Street, Area, City, PIN_Code)
        VALUES (?, ?, ?, ?, ?)
        """,
        theatres,
    )
    conn.executemany(
        "INSERT INTO Screen (Screen_Name, Theatre_ID) VALUES (?, ?)",
        [("Screen 1", 1), ("Screen 2", 1), ("Audi 1", 2)],
    )

    seats = []
    for screen_id in (1, 2, 3):
        for row, seat_type in (("A", "Gold"), ("B", "Gold"), ("C", "Silver"), ("D", "Regular")):
            for num in range(1, 9):
                seats.append((f"{row}{num}", seat_type, screen_id))
    conn.executemany(
        "INSERT INTO Seat (Seat_Number, Seat_Type, Screen_ID) VALUES (?, ?, ?)",
        seats,
    )

    shows = [
        (1, 1, "2026-12-15", "18:30"),
        (1, 2, "2026-12-16", "21:00"),
        (2, 1, "2026-12-15", "21:15"),
        (2, 3, "2026-12-16", "16:00"),
        (3, 3, "2026-12-15", "19:00"),
        (4, 2, "2026-12-16", "18:00"),
        (5, 1, "2026-12-17", "20:00"),
        (5, 3, "2026-12-17", "17:30"),
    ]
    conn.executemany(
        """
        INSERT INTO Movie_Show (Movie_ID, Screen_ID, Show_Date, Start_Time)
        VALUES (?, ?, ?, ?)
        """,
        shows,
    )

    conn.execute(
        """
        INSERT INTO Review (User_ID, Movie_ID, Rating, Comment)
        VALUES (2, 1, 4.5, 'Mind-bending and worth a rewatch.'),
               (3, 3, 5.0, 'Inspiring story, excellent performances.'),
               (2, 4, 4.0, 'Fun action film with great energy.')
        """
    )
    conn.commit()


def init_db() -> None:
    conn = get_connection()
    try:
        conn.executescript(SCHEMA)
        seed(conn)
        conn.commit()
    finally:
        conn.close()
