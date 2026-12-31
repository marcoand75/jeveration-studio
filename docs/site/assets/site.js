/* Jeveration Studio — Project Site Interactions & GitHub Release Loader */
(function () {
  "use strict";

  const REPO = "marcoand75/jeveration-studio";

  function applyTheme(theme) {
    const t = theme === "light" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", t);
    try { localStorage.setItem("jev.site.theme", t); } catch (_) {}
    const btn = document.getElementById("themeToggle");
    if (btn) btn.textContent = t === "dark" ? "🌙" : "☀️";
  }

  function initTheme() {
    applyTheme(document.documentElement.getAttribute("data-theme") || "dark");
    const btn = document.getElementById("themeToggle");
    if (btn) {
      btn.addEventListener("click", () => {
        applyTheme(document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark");
      });
    }
  }

  function initCopyButtons() {
    document.querySelectorAll("pre.code-block").forEach((pre) => {
      if (pre.querySelector(".copy-btn")) return;
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "copy-btn";
      btn.textContent = "Copy";
      btn.addEventListener("click", () => {
        const clone = pre.cloneNode(true);
        const cb = clone.querySelector(".copy-btn");
        if (cb) cb.remove();
        navigator.clipboard?.writeText(clone.innerText.trim());
        btn.textContent = "Copied!";
        setTimeout(() => { btn.textContent = "Copy"; }, 1800);
      });
      pre.appendChild(btn);
    });
  }

  async function initGitHubRelease() {
    const nodes = document.querySelectorAll("[data-gh-release]");
    if (!nodes.length) return;
    try {
      const resp = await fetch(`https://api.github.com/repos/${REPO}/releases/latest`, {
        headers: { Accept: "application/vnd.github+json" }
      });
      if (!resp.ok) return;
      const data = await resp.json();
      const tag = data.tag_name || "v1.0.0";
      document.querySelectorAll("[data-gh-release='version']").forEach((el) => { el.textContent = tag; });
      const dateEl = document.querySelector("[data-gh-release='date']");
      if (dateEl && data.published_at) dateEl.textContent = data.published_at.slice(0, 10);
      const listEl = document.querySelector("[data-gh-release='assets']");
      if (listEl && Array.isArray(data.assets) && data.assets.length) {
        listEl.innerHTML = data.assets.map((a) => {
          const mb = (a.size / (1024 * 1024)).toFixed(1);
          return `<tr><td><a href="${a.browser_download_url}"><strong>${a.name}</strong></a></td><td>${mb} MB</td><td>${a.download_count ?? 0}</td></tr>`;
        }).join("");
      }
    } catch (_) {}
  }

  document.addEventListener("DOMContentLoaded", () => {
    initTheme();
    initCopyButtons();
    initGitHubRelease();
  });
})();
