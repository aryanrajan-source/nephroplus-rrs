// auth.js — lightweight demo auth (client-side). For prototype only.
const Auth = {
  USERS: { agent: { pass: "nephro", role: "Agent" }, admin: { pass: "admin", role: "Admin" } },
  check(u, p) {
    const rec = this.USERS[u];
    return rec && rec.pass === p ? rec.role : null;
  },
  login(u, role) {
    localStorage.setItem("rrs_user", JSON.stringify({ u, role, t: Date.now() }));
  },
  current() {
    try { return JSON.parse(localStorage.getItem("rrs_user")); } catch (e) { return null; }
  },
  logout() { localStorage.removeItem("rrs_user"); location.href = "/login.html"; },
  // dark / light theme (remembered across pages)
  initTheme() {
    const dark = localStorage.getItem("rrs_theme") === "dark";
    document.body.classList.toggle("dark", dark);
    const foot = document.querySelector(".side-foot");
    if (foot && !document.getElementById("theme-toggle")) {
      const b = document.createElement("button");
      b.id = "theme-toggle"; b.className = "theme-toggle";
      const paint = () => { b.innerHTML = document.body.classList.contains("dark") ? "\u2600 Light mode" : "\u263e Dark mode"; };
      paint();
      b.addEventListener("click", () => {
        const d = !document.body.classList.contains("dark");
        document.body.classList.toggle("dark", d);
        localStorage.setItem("rrs_theme", d ? "dark" : "light");
        paint(); window.dispatchEvent(new Event("resize"));
      });
      foot.insertBefore(b, foot.firstChild);
    }
  },
  // collapse/expand sidebar (state remembered across pages)
  initSidebar() {
    this.initTheme();
    const app = document.querySelector(".app");
    if (!app) return;
    const collapsed = localStorage.getItem("rrs_sidebar") === "collapsed";
    app.classList.toggle("collapsed", collapsed);
    this._syncChevrons(app);
    document.querySelectorAll(".js-side-toggle").forEach(btn =>
      btn.addEventListener("click", () => {
        app.classList.toggle("collapsed");
        localStorage.setItem("rrs_sidebar", app.classList.contains("collapsed") ? "collapsed" : "open");
        this._syncChevrons(app);
        window.dispatchEvent(new Event("resize")); // let charts reflow
      }));
  },
  _syncChevrons(app) {
    const col = app.classList.contains("collapsed");
    document.querySelectorAll(".side-edge-toggle").forEach(b => { b.textContent = col ? "\u203a" : "\u2039"; });
  },
  // guard a page: redirect to login if not authenticated
  require() {
    const c = this.current();
    if (!c) { location.href = "/login.html"; return null; }
    return c;
  },
};
