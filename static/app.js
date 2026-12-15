const state = {
  user: null,
  selectedSeats: [],
  currentShow: null,
  currentMovieId: null,
};

async function api(path, options = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.error || "Request failed");
  }
  return data;
}

function $(id) {
  return document.getElementById(id);
}

function showView(name) {
  document.querySelectorAll(".view").forEach((el) => el.classList.add("hidden"));
  $(`view-${name}`).classList.remove("hidden");
  if (name === "movies") loadMovies();
  if (name === "bookings") loadBookings();
}

function closeModal() {
  $("modal").classList.add("hidden");
}

function openModal(html) {
  $("modal-card").innerHTML = html;
  $("modal").classList.remove("hidden");
}

function authMarkup() {
  if (state.user) {
    return `
      <span class="user-chip">Hi, ${state.user.First_Name}</span>
      <button class="ghost" onclick="logout()">Log out</button>
    `;
  }
  return `
    <button class="ghost" onclick="openLogin()">Log in</button>
    <button class="btn" onclick="openRegister()">Register</button>
  `;
}

function renderAuth() {
  $("auth-slot").innerHTML = authMarkup();
}

function openLogin() {
  openModal(`
    <h2>Log in</h2>
    <p class="muted">Demo account: test@email.com / demo123</p>
    <label>Email</label>
    <input id="email" type="email" value="test@email.com">
    <label>Password</label>
    <input id="password" type="password" value="demo123">
    <p class="error" id="form-error"></p>
    <div class="row-actions">
      <button class="ghost" onclick="closeModal()">Cancel</button>
      <button class="btn" onclick="login()">Log in</button>
    </div>
  `);
}

function openRegister() {
  openModal(`
    <h2>Create account</h2>
    <label>First name</label><input id="first_name">
    <label>Last name</label><input id="last_name">
    <label>Email</label><input id="email" type="email">
    <label>Password</label><input id="password" type="password">
    <label>Date of birth</label><input id="date_of_birth" type="date">
    <label>Phone</label><input id="phone">
    <p class="error" id="form-error"></p>
    <div class="row-actions">
      <button class="ghost" onclick="closeModal()">Cancel</button>
      <button class="btn" onclick="register()">Register</button>
    </div>
  `);
}

async function login() {
  try {
    const data = await api("/api/login", {
      method: "POST",
      body: JSON.stringify({
        email: $("email").value,
        password: $("password").value,
      }),
    });
    state.user = data.user;
    renderAuth();
    closeModal();
  } catch (err) {
    $("form-error").textContent = err.message;
  }
}

async function register() {
  try {
    const data = await api("/api/register", {
      method: "POST",
      body: JSON.stringify({
        first_name: $("first_name").value,
        last_name: $("last_name").value,
        email: $("email").value,
        password: $("password").value,
        date_of_birth: $("date_of_birth").value,
        phone: $("phone").value,
      }),
    });
    state.user = data.user;
    renderAuth();
    closeModal();
  } catch (err) {
    $("form-error").textContent = err.message;
  }
}

async function logout() {
  await api("/api/logout", { method: "POST" });
  state.user = null;
  renderAuth();
}

function movieCard(movie) {
  const rating = movie.Average_Rating ? `${movie.Average_Rating} ★` : "New";
  return `
    <article class="card" onclick="openMovie(${movie.Movie_ID})">
      <div class="rating">${rating}</div>
      <h2>${movie.Movie_Name}</h2>
      <p class="muted">${movie.Language} · ${movie.Duration_Minutes} min</p>
      <div class="tags">${(movie.Genres || "")
        .split(", ")
        .filter(Boolean)
        .map((g) => `<span class="tag">${g}</span>`)
        .join("")}</div>
    </article>
  `;
}

async function loadMovies() {
  const movies = await api("/api/movies");
  $("movie-grid").innerHTML = movies.map(movieCard).join("");
}

async function openMovie(id) {
  state.currentMovieId = id;
  const movie = await api(`/api/movies/${id}`);
  $("view-movie").innerHTML = `
    <button class="ghost" onclick="showView('movies')">← All movies</button>
    <p class="eyebrow">${(movie.genres || []).join(" · ")}</p>
    <h1>${movie.Movie_Name}</h1>
    <p class="muted">
      ${movie.Language} · ${movie.Duration_Minutes} min · Released ${movie.Release_Date}
      · <span class="rating">${movie.Average_Rating || "No"} rating</span>
    </p>
    <h2>Shows</h2>
    ${movie.shows
      .map(
        (s) => `
      <div class="show-row">
        <div>
          <strong>${s.Show_Date} · ${s.Start_Time.slice(0, 5)}</strong>
          <div class="muted">${s.Theatre_Name}, ${s.Area} · ${s.Screen_Name} · Ends ${s.End_Time}</div>
        </div>
        <button class="btn" onclick="openSeats(${s.Show_ID})">Book</button>
      </div>
    `
      )
      .join("")}
    <h2>Reviews</h2>
    ${movie.reviews
      .map(
        (r) => `
      <div class="panel" style="margin-bottom:10px">
        <strong>${r.First_Name} ${r.Last_Name || ""}</strong>
        <span class="rating"> ${r.Rating} ★</span>
        <p class="muted">${r.Comment || ""}</p>
      </div>
    `
      )
      .join("") || "<p class='muted'>No reviews yet.</p>"}
    <div class="panel">
      <h2 style="margin-top:0">Write a review</h2>
      <label>Rating (1-5)</label>
      <input id="review-rating" type="number" min="1" max="5" step="0.5" value="4">
      <label>Comment</label>
      <textarea id="review-comment" rows="3"></textarea>
      <p class="error" id="review-error"></p>
      <button class="btn" onclick="submitReview(${movie.Movie_ID})">Save review</button>
    </div>
  `;
  showView("movie");
}

async function submitReview(movieId) {
  if (!state.user) {
    openLogin();
    return;
  }
  try {
    await api("/api/reviews", {
      method: "POST",
      body: JSON.stringify({
        movie_id: movieId,
        rating: $("review-rating").value,
        comment: $("review-comment").value,
      }),
    });
    openMovie(movieId);
  } catch (err) {
    $("review-error").textContent = err.message;
  }
}

function seatClass(seat) {
  if (seat.Booked) return "seat booked";
  const selected = state.selectedSeats.includes(seat.Seat_ID) ? " selected" : "";
  return `seat ${seat.Seat_Type.toLowerCase()}${selected}`;
}

function priceFor(type) {
  return { Gold: 250, Silver: 180, Regular: 150 }[type] || 150;
}

function toggleSeat(id, booked) {
  if (booked) return;
  const idx = state.selectedSeats.indexOf(id);
  if (idx >= 0) state.selectedSeats.splice(idx, 1);
  else state.selectedSeats.push(id);
  renderSeatMap();
}

function renderSeatMap() {
  const show = state.currentShow;
  const selected = show.seats.filter((s) => state.selectedSeats.includes(s.Seat_ID));
  const total = selected.reduce((sum, s) => sum + priceFor(s.Seat_Type), 0);
  $("view-seats").innerHTML = `
    <button class="ghost" onclick="openMovie(${state.currentMovieId})">← Back</button>
    <p class="eyebrow">${show.Theatre_Name} · ${show.Screen_Name}</p>
    <h1>${show.Movie_Name}</h1>
    <p class="muted">${show.Show_Date} · ${show.Start_Time.slice(0, 5)}</p>
    <div class="screen-wrap">
      <div class="screen">Screen</div>
      <div class="seat-grid">
        ${show.seats
          .map(
            (s) => `
          <button class="${seatClass(s)}" onclick="toggleSeat(${s.Seat_ID}, ${s.Booked})">
            ${s.Seat_Number}
          </button>
        `
          )
          .join("")}
      </div>
      <div class="legend">
        <span><i class="dot" style="background:#e8c47a"></i>Gold ₹250</span>
        <span><i class="dot" style="background:#9aa0b8"></i>Silver ₹180</span>
        <span><i class="dot" style="background:#3a334c"></i>Regular ₹150</span>
        <span><i class="dot" style="background:#3a3030"></i>Booked</span>
      </div>
    </div>
    <div class="summary panel">
      <div>
        <div>${selected.length ? selected.map((s) => s.Seat_Number).join(", ") : "No seats selected"}</div>
        <div class="muted">Payment method:
          <select id="pay-method" style="width:auto">
            <option>UPI</option>
            <option>Card</option>
            <option>Net Banking</option>
          </select>
        </div>
      </div>
      <div>
        <strong>₹${total}</strong>
        <button class="btn" ${selected.length ? "" : "disabled"} onclick="bookSeats()">Confirm booking</button>
      </div>
    </div>
    <p class="error" id="book-error"></p>
  `;
}

async function openSeats(showId) {
  if (!state.user) {
    openLogin();
    return;
  }
  state.selectedSeats = [];
  state.currentShow = await api(`/api/shows/${showId}/seats`);
  renderSeatMap();
  showView("seats");
}

async function bookSeats() {
  try {
    await api("/api/bookings", {
      method: "POST",
      body: JSON.stringify({
        show_id: state.currentShow.Show_ID,
        seat_ids: state.selectedSeats,
        payment_method: $("pay-method").value,
      }),
    });
    showView("bookings");
  } catch (err) {
    $("book-error").textContent = err.message;
  }
}

async function loadBookings() {
  if (!state.user) {
    $("booking-list").innerHTML = `<p class="muted">Log in to see your tickets.</p>`;
    return;
  }
  const bookings = await api("/api/bookings");
  if (!bookings.length) {
    $("booking-list").innerHTML = `<p class="muted">No bookings yet.</p>`;
    return;
  }
  $("booking-list").innerHTML = bookings
    .map(
      (b) => `
    <div class="booking">
      <div>
        <strong>#${b.Booking_ID} · ${b.Movie_Name}</strong>
        <div class="muted">${b.Show_Date} ${b.Start_Time.slice(0, 5)} · ${b.Theatre_Name} · ${b.Screen_Name}</div>
        <div class="muted">Seats: ${b.Seats || "-"} · ${b.Payment_Method} (${b.Payment_Status})</div>
      </div>
      <div>
        <div class="ok">${b.Booking_Status}</div>
        <strong>₹${b.Total_Amount}</strong>
      </div>
    </div>
  `
    )
    .join("");
}

$("modal").addEventListener("click", (e) => {
  if (e.target.id === "modal") closeModal();
});

(async function init() {
  const me = await api("/api/me");
  state.user = me.user;
  renderAuth();
  showView("movies");
})();
