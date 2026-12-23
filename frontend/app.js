const API = "http://127.0.0.1:8000";

// ---------- Helpers used by every page ----------

function showMessage(text, isError = false) {
  const box = document.getElementById("message");
  box.textContent = text;
  box.classList.toggle("error", isError);
}

function logOut() {
  localStorage.removeItem("token");
  window.location.href = "login.html";
}

// Sends one request to the backend and returns its answer.
async function callApi(path, options = {}) {
  const token = localStorage.getItem("token");
  const headers = { ...options.headers };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  let response;
  try {
    response = await fetch(API + path, { ...options, headers });
  } catch {
    throw new Error("Cannot reach MoodMap. Is the backend running?");
  }

  // 401 while holding a token means the token expired, so log in again.
  if (response.status === 401 && token) {
    logOut();
  }

  const data = await response.json();
  if (!response.ok) {
    const text = typeof data.detail === "string" ? data.detail : "Please check what you typed.";
    throw new Error(text);
  }
  return data;
}

function sendJson(path, data) {
  return callApi(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
}

async function logIn(email, password) {
  localStorage.removeItem("token");
  // The login route expects form data, and calls the email "username".
  const form = new URLSearchParams({ username: email, password: password });
  const data = await callApi("/auth/login", { method: "POST", body: form });
  localStorage.setItem("token", data.access_token);
  window.location.href = "dashboard.html";
}

// Runs "action" when a form is submitted, and shows any error on the page.
function onSubmit(form, waitingText, action) {
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const button = form.querySelector("button[type=submit]");
    button.disabled = true;
    showMessage(waitingText);
    try {
      await action();
    } catch (error) {
      showMessage(error.message, true);
    } finally {
      button.disabled = false;
    }
  });
}

// ---------- Login page ----------

const loginForm = document.getElementById("login-form");
if (loginForm) {
  onSubmit(loginForm, "Logging in...", () =>
    logIn(loginForm.email.value, loginForm.password.value)
  );
}

// ---------- Signup page ----------

const signupForm = document.getElementById("signup-form");
if (signupForm) {
  onSubmit(signupForm, "Creating your account...", async () => {
    const email = signupForm.email.value;
    const password = signupForm.password.value;
    const name = signupForm.elements.name.value;
    await sendJson("/auth/signup", { name, email, password });
    await logIn(email, password);
  });
}

// ---------- Dashboard page ----------

const IDEA_LABELS = { task: "Try this now", music: "Music", food: "Food", challenge: "5-minute challenge" };

// Builds the reply: the personal message, then the four ideas.
function replyElements(suggestion) {
  const parts = [];
  if (suggestion.message) {
    const message = document.createElement("p");
    message.className = "reply-message";
    message.textContent = suggestion.message;
    parts.push(message);
  }
  const list = document.createElement("dl");
  for (const [key, label] of Object.entries(IDEA_LABELS)) {
    const term = document.createElement("dt");
    term.textContent = label;
    const detail = document.createElement("dd");
    detail.textContent = suggestion[key];
    list.append(term, detail);
  }
  parts.push(list);
  return parts;
}

// Shows the reply to one mood in the "MoodMap says" box.
function showSuggestions(mood, isNew) {
  const box = document.getElementById("suggestions");
  box.hidden = !mood.suggestion;
  if (!mood.suggestion) {
    return;
  }
  const label = isNew ? "For the mood you just saved" : "For your last mood";
  document.getElementById("reply-for").textContent =
    `${label}: ${EMOJI[mood.mood]} ${mood.mood} ${mood.score}/10`;
  document.getElementById("reply-body").replaceChildren(...replyElements(mood.suggestion));
  document.getElementById("ideas-source").textContent =
    mood.suggestion.source === "built-in"
      ? "Quick ideas: the AI is not available right now."
      : "Written by AI for this mood.";
  if (isNew) {
    box.scrollIntoView({ behavior: "smooth", block: "start" });
  }
}

async function showWelcome() {
  try {
    const user = await callApi("/auth/me");
    document.getElementById("welcome").textContent = `Hello, ${user.name}!`;
  } catch (error) {
    showMessage(error.message, true);
  }
}

const EMOJI = { happy: "😊", calm: "😌", tired: "😴", stressed: "😰", sad: "😢", angry: "😠" };
const HISTORY_SIZE = 20;
let chart = null;
let chartDays = 7;

// Makes a list like ["2026-12-13", ..., "2026-12-19"], ending today.
function lastDays(count) {
  const list = [];
  for (let ago = count - 1; ago >= 0; ago--) {
    const day = new Date();
    day.setDate(day.getDate() - ago);
    const month = String(day.getMonth() + 1).padStart(2, "0");
    const date = String(day.getDate()).padStart(2, "0");
    list.push(`${day.getFullYear()}-${month}-${date}`);
  }
  return list;
}

function shortDate(text) {
  return new Date(`${text}T00:00`).toLocaleDateString("en-IN", { day: "numeric", month: "short" });
}

function drawChart(labels, scores) {
  if (chart) {
    chart.destroy();
  }
  chart = new Chart(document.getElementById("mood-chart"), {
    type: "line",
    data: {
      labels: labels,
      datasets: [{
        label: "Average score",
        data: scores,
        borderColor: "#1d7566",
        backgroundColor: "#1d7566",
        borderWidth: 2,
        pointRadius: 4,
        pointHoverRadius: 6,
        spanGaps: true, // join the dots across days with no mood
      }],
    },
    options: {
      maintainAspectRatio: false,
      interaction: { mode: "index", intersect: false },
      plugins: { legend: { display: false } },
      scales: {
        y: { min: 1, max: 10, ticks: { stepSize: 3, color: "#566a66" }, grid: { color: "#e3ebe9" } },
        x: { ticks: { maxTicksLimit: 7, maxRotation: 0, color: "#566a66" }, grid: { display: false } },
      },
      layout: { padding: { top: 8 } },
    },
  });
}

async function showChart() {
  const message = document.getElementById("chart-message");
  const days = chartDays;
  try {
    const stats = await callApi(`/moods/stats?days=${days}`);
    if (days !== chartDays) {
      return; // another button was clicked while we were waiting
    }
    if (typeof Chart === "undefined") {
      throw new Error("The chart needs an internet connection to load.");
    }
    const scoreByDay = {};
    for (const item of stats) {
      scoreByDay[item.day] = item.average_score;
    }
    const dates = lastDays(days);
    drawChart(dates.map(shortDate), dates.map((day) => scoreByDay[day] ?? null));
    message.textContent = stats.length ? "" : "No moods in this period yet.";
  } catch (error) {
    message.textContent = error.message;
  }
}

async function showHistory() {
  const list = document.getElementById("history");
  const message = document.getElementById("history-message");
  try {
    const moods = await callApi("/moods");
    list.replaceChildren();
    for (const mood of moods.slice(0, HISTORY_SIZE)) {
      const item = document.createElement("li");

      const when = document.createElement("span");
      when.className = "when";
      when.textContent = new Date(mood.created_at).toLocaleString("en-IN", {
        day: "numeric", month: "short", hour: "numeric", minute: "2-digit",
      });

      const title = document.createElement("strong");
      title.textContent = `${EMOJI[mood.mood]} ${mood.mood} ${mood.score}/10`;
      item.append(when, title);

      if (mood.note) {
        const note = document.createElement("p");
        note.textContent = mood.note;
        item.append(note);
      }
      if (mood.suggestion) {
        const reply = document.createElement("details");
        const summary = document.createElement("summary");
        summary.textContent = "Show reply";
        reply.append(summary, ...replyElements(mood.suggestion));
        item.append(reply);
      }
      list.append(item);
    }

    if (moods.length === 0) {
      message.textContent = "No moods yet. Save your first one above.";
    } else if (moods.length > HISTORY_SIZE) {
      message.textContent = `Showing your latest ${HISTORY_SIZE} moods.`;
    } else {
      message.textContent = "";
    }
    return moods;
  } catch (error) {
    message.textContent = error.message;
    return [];
  }
}

const moodForm = document.getElementById("mood-form");
if (moodForm) {
  if (!localStorage.getItem("token")) {
    logOut();
  } else {
    showWelcome();
    showChart();
    // After a refresh, show the reply to the latest mood again.
    showHistory().then((moods) => {
      if (moods.length > 0) {
        showSuggestions(moods[0], false);
      }
    });
  }

  for (const button of document.querySelectorAll(".range")) {
    button.addEventListener("click", () => {
      chartDays = Number(button.dataset.days);
      for (const other of document.querySelectorAll(".range")) {
        other.setAttribute("aria-pressed", String(other === button));
      }
      showChart();
    });
  }

  document.getElementById("logout").addEventListener("click", logOut);

  const score = document.getElementById("score");
  const scoreText = document.getElementById("score-text");
  score.addEventListener("input", () => {
    scoreText.textContent = score.value;
  });

  onSubmit(moodForm, "⏳ Thinking about your mood... this can take a few seconds.", async () => {
    const saved = await sendJson("/moods", {
      mood: moodForm.elements.mood.value,
      score: Number(score.value),
      note: document.getElementById("note").value.trim() || null,
    });

    moodForm.reset();
    scoreText.textContent = score.value;
    showMessage("Mood saved!");
    showSuggestions(saved, true);
    showChart();
    showHistory();
  });
}
