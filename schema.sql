-- ============================================
-- ONLINE MOVIE TICKET BOOKING SYSTEM
-- DATABASE IMPLEMENTATION
-- MySQL 8.0
-- ============================================


-- STEP 1: CREATE DATABASE

CREATE DATABASE IF NOT EXISTS MovieTicketBooking;

USE MovieTicketBooking;


-- ============================================
-- STEP 2: CREATE USERS TABLE
-- ============================================

CREATE TABLE Users (
    User_ID INT PRIMARY KEY AUTO_INCREMENT,
    First_Name VARCHAR(50) NOT NULL,
    Last_Name VARCHAR(50),
    Email VARCHAR(100) UNIQUE NOT NULL,
    Password VARCHAR(255) NOT NULL,
    Date_of_Birth DATE
);


-- ============================================
-- STEP 3: CREATE USER_PHONE TABLE
-- Multivalued attribute: Phone_Number
-- ============================================

CREATE TABLE User_Phone (
    User_ID INT,
    Phone_Number VARCHAR(15),

    PRIMARY KEY (User_ID, Phone_Number),

    FOREIGN KEY (User_ID)
    REFERENCES Users(User_ID)
    ON DELETE CASCADE
);


-- ============================================
-- STEP 4: CREATE MOVIE TABLE
-- ============================================

CREATE TABLE Movie (
    Movie_ID INT PRIMARY KEY AUTO_INCREMENT,
    Movie_Name VARCHAR(100) NOT NULL,
    Language VARCHAR(50),
    Duration_Minutes INT,
    Release_Date DATE
);


-- ============================================
-- STEP 5: CREATE MOVIE_GENRE TABLE
-- Multivalued attribute: Genre
-- ============================================

CREATE TABLE Movie_Genre (
    Movie_ID INT,
    Genre VARCHAR(50),

    PRIMARY KEY (Movie_ID, Genre),

    FOREIGN KEY (Movie_ID)
    REFERENCES Movie(Movie_ID)
    ON DELETE CASCADE
);


-- ============================================
-- STEP 6: CREATE THEATRE TABLE
-- Composite attribute: Address
-- ============================================

CREATE TABLE Theatre (
    Theatre_ID INT PRIMARY KEY AUTO_INCREMENT,
    Theatre_Name VARCHAR(100) NOT NULL,
    Street VARCHAR(100),
    Area VARCHAR(100),
    City VARCHAR(50),
    PIN_Code VARCHAR(10)
);


-- ============================================
-- STEP 7: CREATE SCREEN TABLE
-- ============================================

CREATE TABLE Screen (
    Screen_ID INT PRIMARY KEY AUTO_INCREMENT,
    Screen_Name VARCHAR(50),
    Theatre_ID INT NOT NULL,

    FOREIGN KEY (Theatre_ID)
    REFERENCES Theatre(Theatre_ID)
);


-- ============================================
-- STEP 8: CREATE SEAT TABLE
-- ============================================

CREATE TABLE Seat (
    Seat_ID INT PRIMARY KEY AUTO_INCREMENT,
    Seat_Number VARCHAR(10) NOT NULL,
    Seat_Type VARCHAR(30),
    Screen_ID INT NOT NULL,

    FOREIGN KEY (Screen_ID)
    REFERENCES Screen(Screen_ID),

    UNIQUE (Screen_ID, Seat_Number)
);


-- ============================================
-- STEP 9: CREATE MOVIE_SHOW TABLE
-- ============================================

CREATE TABLE Movie_Show (
    Show_ID INT PRIMARY KEY AUTO_INCREMENT,
    Movie_ID INT NOT NULL,
    Screen_ID INT NOT NULL,
    Show_Date DATE NOT NULL,
    Start_Time TIME NOT NULL,

    FOREIGN KEY (Movie_ID)
    REFERENCES Movie(Movie_ID),

    FOREIGN KEY (Screen_ID)
    REFERENCES Screen(Screen_ID)
);


-- ============================================
-- STEP 10: CREATE BOOKING TABLE
-- ============================================

CREATE TABLE Booking (
    Booking_ID INT PRIMARY KEY AUTO_INCREMENT,
    User_ID INT NOT NULL,
    Show_ID INT NOT NULL,

    Booking_Date DATETIME DEFAULT CURRENT_TIMESTAMP,

    Booking_Status VARCHAR(20)
    DEFAULT 'Pending',

    FOREIGN KEY (User_ID)
    REFERENCES Users(User_ID),

    FOREIGN KEY (Show_ID)
    REFERENCES Movie_Show(Show_ID),

    UNIQUE (Booking_ID, Show_ID),

    CHECK (
        Booking_Status IN
        ('Pending', 'Confirmed', 'Cancelled')
    )
);


-- ============================================
-- STEP 11: CREATE BOOKING_DETAILS TABLE
-- ============================================

CREATE TABLE Booking_Details (
    Booking_Detail_ID INT PRIMARY KEY AUTO_INCREMENT,

    Booking_ID INT NOT NULL,
    Show_ID INT NOT NULL,
    Seat_ID INT NOT NULL,

    Ticket_Price DECIMAL(10,2) NOT NULL,

    FOREIGN KEY (Booking_ID, Show_ID)
    REFERENCES Booking(Booking_ID, Show_ID),

    FOREIGN KEY (Seat_ID)
    REFERENCES Seat(Seat_ID),

    UNIQUE (Show_ID, Seat_ID),

    CHECK (Ticket_Price >= 0)
);


-- ============================================
-- STEP 12: CREATE PAYMENT TABLE
-- ============================================

CREATE TABLE Payment (
    Payment_ID INT PRIMARY KEY AUTO_INCREMENT,

    Booking_ID INT NOT NULL,

    Payment_Date DATETIME DEFAULT CURRENT_TIMESTAMP,

    Amount DECIMAL(10,2) NOT NULL,

    Payment_Method VARCHAR(30),

    Payment_Status VARCHAR(20),

    FOREIGN KEY (Booking_ID)
    REFERENCES Booking(Booking_ID),

    CHECK (Amount >= 0),

    CHECK (
        Payment_Status IN
        ('Pending', 'Successful', 'Failed', 'Refunded')
    )
);


-- ============================================
-- STEP 13: CREATE REVIEW TABLE
-- ============================================

CREATE TABLE Review (
    Review_ID INT PRIMARY KEY AUTO_INCREMENT,

    User_ID INT NOT NULL,
    Movie_ID INT NOT NULL,

    Rating DECIMAL(2,1),

    Comment VARCHAR(500),

    FOREIGN KEY (User_ID)
    REFERENCES Users(User_ID),

    FOREIGN KEY (Movie_ID)
    REFERENCES Movie(Movie_ID),

    UNIQUE (User_ID, Movie_ID),

    CHECK (Rating BETWEEN 1 AND 5)
);


-- ============================================
-- STEP 14: CREATE DERIVED ATTRIBUTE VIEWS
-- ============================================


-- VIEW 1: CALCULATE USER AGE

CREATE VIEW User_Age_View AS
SELECT
    User_ID,
    First_Name,
    Last_Name,
    Date_of_Birth,

    TIMESTAMPDIFF(
        YEAR,
        Date_of_Birth,
        CURDATE()
    ) AS Age

FROM Users;


-- VIEW 2: CALCULATE MOVIE AVERAGE RATING

CREATE VIEW Movie_Rating_View AS
SELECT
    M.Movie_ID,
    M.Movie_Name,

    ROUND(AVG(R.Rating), 2) AS Average_Rating

FROM Movie M

LEFT JOIN Review R
ON M.Movie_ID = R.Movie_ID

GROUP BY
    M.Movie_ID,
    M.Movie_Name;


-- VIEW 3: CALCULATE BOOKING TOTAL AMOUNT

CREATE VIEW Booking_Total_View AS
SELECT
    B.Booking_ID,
    B.User_ID,
    B.Show_ID,

    COALESCE(
        SUM(BD.Ticket_Price), 0
    ) AS Total_Amount

FROM Booking B

LEFT JOIN Booking_Details BD
ON B.Booking_ID = BD.Booking_ID

GROUP BY
    B.Booking_ID,
    B.User_ID,
    B.Show_ID;


-- VIEW 4: CALCULATE SHOW END TIME

CREATE VIEW Show_Schedule_View AS
SELECT
    S.Show_ID,
    M.Movie_Name,
    S.Show_Date,
    S.Start_Time,

    ADDTIME(
        S.Start_Time,
        SEC_TO_TIME(M.Duration_Minutes * 60)
    ) AS End_Time

FROM Movie_Show S

JOIN Movie M
ON S.Movie_ID = M.Movie_ID;
