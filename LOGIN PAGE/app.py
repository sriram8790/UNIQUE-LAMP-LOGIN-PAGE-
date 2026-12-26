import os, sqlite3
from flask import Flask, request, jsonify
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
DB = os.path.join(app.root_path, "users.db")

def query(sql, args=()):
    con = sqlite3.connect(DB)
    try:
        with con:  # commits on success
            return con.execute(sql, args).fetchone()
    finally:
        con.close()

query("CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY, password_hash TEXT NOT NULL)")

PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CodeMentor AI</title>
<style>
  * { box-sizing: border-box; }
  body { margin: 0; min-height: 100vh; background: #0f5c3a; color: #fff; font-family: "Trebuchet MS", sans-serif; text-align: center; padding: 16px; }
  h1 { font-size: clamp(1.6rem, 5vw, 3rem); letter-spacing: 2px; }
  [hidden] { display: none !important; }
  @media (prefers-reduced-motion: reduce) { .eyes, .mouth { animation: none !important; } }
  svg { width: min(320px, 90vw); overflow: visible; }
  #thread { cursor: pointer; }
  .eyes, .mouth { transform-box: fill-box; transform-origin: center; }
  .eyes { animation: eyes 4s ease-in-out infinite; }
  .mouth { transform-origin: top; animation: talk 1.6s ease-in-out infinite; }
  @keyframes eyes { 0%,100% { transform: translateY(0); } 25% { transform: translateY(-5px); } 50% { transform: translateY(0) scaleY(1); } 55% { transform: scaleY(.15); } 60% { transform: scaleY(1); } }
  @keyframes talk { 0%,100% { transform: scale(1, .2); } 50% { transform: scale(.9, 1); } }
  #thread:focus-visible circle { stroke: #fff; stroke-width: 4; }
  .columns { display: flex; flex-wrap: wrap; gap: 24px; justify-content: center; margin-top: 32px; }
  .card { background: #fff; color: #123; border-radius: 14px; padding: 24px; width: 300px; }
  input, button { width: 100%; padding: 12px; margin-top: 10px; border-radius: 8px; font-size: 1rem; }
  input { border: 1px solid #9ab; }
  button { border: 0; background: #0f5c3a; color: #fff; cursor: pointer; }
  #error { background: #fff; color: #d00000; font-weight: bold; font-size: 1.4rem; padding: 12px; border-radius: 8px; }
  #welcome h2 { font-size: clamp(2.5rem, 10vw, 5rem); background: linear-gradient(90deg,#ff5f6d,#ffc371,#fff36b,#6bffb0,#6bc5ff,#d38bff); -webkit-background-clip: text; background-clip: text; color: transparent; }
  #wipe { position: fixed; inset: 0; background: #fff; z-index: 10; pointer-events: none; clip-path: circle(0 at 100% 100%); transition: clip-path .5s ease-in, opacity .5s ease; }
  #wipe.cover { clip-path: circle(150% at 100% 100%); }
  #wipe.fade { opacity: 0; }
  #loginPage .card { animation: rise .8s cubic-bezier(.2,.8,.2,1) both; }
  #loginPage .card:nth-child(2) { animation-delay: .15s; }
  @keyframes rise { from { opacity: 0; transform: translateY(50px) scale(.95); } to { opacity: 1; transform: none; } }
  @media (prefers-reduced-motion: reduce) { #wipe { display: none; } #loginPage .card { animation: none; } }
</style>
</head>
<body>
  <div id="wipe" aria-hidden="true"></div>
  <div id="error" role="alert" hidden>INVALID CREDENTIALS</div>
  <h1>WELCOME TO CODEMENTOR AI</h1>

  <section id="lampPage">
    <svg viewBox="0 0 300 360">
      <ellipse cx="150" cy="335" rx="75" ry="14" fill="#d9a441"/>
      <rect x="141" y="150" width="18" height="185" fill="#d9a441"/>
      <path d="M90 30 H210 L260 160 H40 Z" fill="#ffe27a"/>
      <!-- calm face -->
      <path class="eyes" d="M105 82 q14 -16 28 0 M167 82 q14 -16 28 0" fill="none" stroke="#3a2a00" stroke-width="6" stroke-linecap="round"/>
      <g class="mouth">
        <path d="M115 112 H185 Q180 140 150 140 Q120 140 115 112 Z" fill="#3a2a00" stroke="#3a2a00" stroke-width="6" stroke-linejoin="round"/>
      </g>
      <g id="thread" tabindex="0" role="button" aria-label="Pull the thread to sign in">
        <path id="cord" d="M225 160 Q225 202 225 245" fill="none" stroke="#fff" stroke-width="3"/>
        <circle id="knob" cx="225" cy="256" r="13" fill="#ff7a7a"/>
      </g>
    </svg>
    <p>Pull the thread to continue</p>
  </section>

  <section id="loginPage" class="columns" hidden>
    <div class="card">
      <h2>Create an account</h2>
      <button id="showCreate">Create an account</button>
      <form id="register" hidden>
        <input name="username" placeholder="Create a username" required minlength="3">
        <input name="password" type="password" placeholder="Create a password" required minlength="8">
        <button>Save account</button>
      </form>
      <p id="note" role="status"></p>
    </div>
    <div class="card">
      <h2>Sign in</h2>
      <form id="login">
        <input name="username" placeholder="Username" required>
        <input name="password" type="password" placeholder="Password" required>
        <button>Sign in</button>
      </form>
    </div>
  </section>

  <section id="welcome" hidden><h2>YOU ARE WELCOME</h2></section>

<script>
const $ = id => document.getElementById(id);

let pulledAt = null;
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;

function drawThread(now) {
  let stretch = 0, swing = calm ? 0 : Math.sin(now / 600) * 6;
  if (pulledAt !== null) {
    const t = (now - pulledAt) / 1000;
    if (t < 0.3) stretch = 90 * Math.sin((t / 0.3) * Math.PI / 2);      // stretch down
    else {
      const u = t - 0.3, fade = Math.exp(-3 * u);
      stretch = 90 * fade * Math.cos(18 * u);                             // bounce back
      swing = 40 * fade * Math.sin(22 * u);                               // wobble
    }
  }
  const end = 245 + stretch;
  $("cord").setAttribute("d", `M225 160 Q${225 + swing} ${(160 + end) / 2} ${225 + swing / 2} ${end}`);
  $("knob").setAttribute("cx", 225 + swing / 2);
  $("knob").setAttribute("cy", end + 11);
  if (!$("lampPage").hidden) requestAnimationFrame(drawThread);
}
requestAnimationFrame(drawThread);

function pull() {
  if (pulledAt !== null) return;
  pulledAt = performance.now();
  setTimeout(() => $("wipe").classList.add("cover"), 1200);             // white sweeps in (0.5s)
  setTimeout(() => {
    $("lampPage").hidden = true;
    $("loginPage").hidden = false;
    $("wipe").classList.add("fade");                                     // reveal the login page
  }, 1700);
}
$("thread").addEventListener("click", pull);
$("thread").addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); pull(); } });
$("showCreate").onclick = () => { $("showCreate").hidden = true; $("register").hidden = false; };

async function send(url, form) {
  try {
    const res = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(Object.fromEntries(new FormData(form))) });
    return await res.json();
  } catch {
    return { ok: false, offline: true, message: "Could not reach the server. Try again." };
  }
}

$("register").onsubmit = async e => {
  e.preventDefault();
  const form = e.target, data = await send("/register", form);
  $("note").textContent = data.message;
  if (data.ok) form.reset();
};

$("login").onsubmit = async e => {
  e.preventDefault();
  $("error").hidden = true;
  const data = await send("/login", e.target);
  if (data.ok) { $("loginPage").hidden = true; $("welcome").hidden = false; }
  else {
    $("error").textContent = data.offline ? data.message : "INVALID CREDENTIALS";
    $("error").hidden = false;
  }
};
</script>
</body>
</html>
"""

@app.get("/")
def home():
    return PAGE

def read_form():
    data = request.get_json(silent=True) or {}
    return str(data.get("username", "")).strip(), str(data.get("password", ""))

@app.post("/register")
def register():
    user, pw = read_form()
    if len(user) < 3 or len(pw) < 8:
        return jsonify(ok=False, message="Username needs 3+ characters, password 8+."), 400
    try:
        query("INSERT INTO users VALUES (?, ?)", (user, generate_password_hash(pw)))
    except sqlite3.IntegrityError:
        return jsonify(ok=False, message="That username is taken."), 409
    return jsonify(ok=True, message="Account created. You can sign in now.")

@app.post("/login")
def login():
    user, pw = read_form()
    row = query("SELECT password_hash FROM users WHERE username = ?", (user,))
    if row and check_password_hash(row[0], pw):
        return jsonify(ok=True)
    return jsonify(ok=False), 401

if __name__ == "__main__":
    app.run(debug=True)