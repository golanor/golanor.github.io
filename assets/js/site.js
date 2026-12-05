(() => {
  "use strict";

  // ── Conditional Popover Polyfill ────────────────────────────────────────
  if (!Object.hasOwn(HTMLElement.prototype, "popover")) {
    import("https://unpkg.com/@oddbird/popover-polyfill@latest/dist/popover.min.js").catch(() => {});
  }

  // ── 2-State Theme Toggle (System default <-> explicit opposite) ─────────
  const STORAGE_KEY = "color-scheme";
  const metaColorScheme = document.querySelector('meta[name="color-scheme"]');
  const darkQuery = window.matchMedia("(prefers-color-scheme: dark)");
  const themeBtn = document.getElementById("theme-toggle");

  function getStoredScheme() {
    try {
      const v = localStorage.getItem(STORAGE_KEY);
      return v === "light" || v === "dark" ? v : null;
    } catch {
      return null;
    }
  }

  function setStoredScheme(value) {
    try {
      if (value === null) {
        localStorage.removeItem(STORAGE_KEY);
      } else {
        localStorage.setItem(STORAGE_KEY, value);
      }
    } catch {
      // Storage blocked; page-local meta update still works.
    }
  }

  function getResolvedScheme() {
    const stored = getStoredScheme();
    if (stored) return stored;
    return darkQuery.matches ? "dark" : "light";
  }

  function syncGiscusTheme(scheme) {
    const iframe = document.querySelector("iframe.giscus-frame");
    if (!iframe || !iframe.contentWindow) return;
    iframe.contentWindow.postMessage(
      { giscus: { setConfig: { theme: scheme } } },
      "https://giscus.app"
    );
  }

  function applyScheme(stored) {
    if (metaColorScheme) {
      metaColorScheme.content = stored ?? "light dark";
    }
    syncGiscusTheme(stored ?? (darkQuery.matches ? "dark" : "light"));
  }

  if (themeBtn) {
    themeBtn.addEventListener("click", () => {
      const current = getResolvedScheme();
      const target = current === "dark" ? "light" : "dark";
      const system = darkQuery.matches ? "dark" : "light";
      const nextStored = target === system ? null : target;
      setStoredScheme(nextStored);
      applyScheme(nextStored);
    });
  }

  window.addEventListener("storage", (event) => {
    if (event.key !== STORAGE_KEY) return;
    const val = event.newValue === "light" || event.newValue === "dark" ? event.newValue : null;
    applyScheme(val);
  });

  darkQuery.addEventListener("change", () => {
    if (!getStoredScheme()) {
      syncGiscusTheme(darkQuery.matches ? "dark" : "light");
    }
  });

  // ── Responsive Navbar Controller ────────────────────────────────────────
  const header = document.querySelector(".site-header");
  const inner = header?.querySelector(".header-inner");
  const menu = document.getElementById("site-menu");

  if (header && inner && menu) {
    let lastCollapsedWidth = 0;

    function updateNavLayout() {
      const currentlyWide = header.classList.contains("is-wide");
      const currentWidth = header.clientWidth;

      if (!currentlyWide && lastCollapsedWidth > 0 && currentWidth <= lastCollapsedWidth) {
        return;
      }

      let wasOpen = false;
      try {
        wasOpen = menu.matches(":popover-open");
      } catch {
        wasOpen = menu.classList.contains(":popover-open");
      }

      header.classList.add("is-measuring");
      menu.removeAttribute("popover");
      header.classList.add("is-wide");

      const fits = inner.scrollWidth <= inner.clientWidth;

      if (fits) {
        lastCollapsedWidth = 0;
      } else {
        header.classList.remove("is-wide");
        menu.setAttribute("popover", "auto");
        lastCollapsedWidth = currentWidth;
        if (wasOpen && typeof menu.showPopover === "function") {
          try {
            menu.showPopover();
          } catch {
            // Ignore if popover cannot be reopened.
          }
        }
      }

      requestAnimationFrame(() => {
        header.classList.remove("is-measuring");
      });
    }

    const observer = new ResizeObserver(() => {
      updateNavLayout();
    });
    observer.observe(header);
    observer.observe(menu);
    updateNavLayout();
  }

  // ── Accessible Code Blocks & Copy Buttons ───────────────────────────────
  document.querySelectorAll("pre").forEach((pre, index) => {
    if (!pre.hasAttribute("tabindex")) {
      pre.setAttribute("tabindex", "0");
    }
    if (!pre.hasAttribute("role")) {
      pre.setAttribute("role", "region");
    }
    if (!pre.hasAttribute("aria-label")) {
      pre.setAttribute("aria-label", `Code block ${index + 1}`);
    }

    if (pre.closest(".bibtex-wrap")) return;

    const code = pre.querySelector("code");
    if (!code) return;

    const wrap = document.createElement("div");
    wrap.className = "code-block-wrap";
    pre.parentNode.insertBefore(wrap, pre);
    wrap.appendChild(pre);

    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "copy-btn";
    btn.textContent = "Copy";
    btn.setAttribute("aria-label", "Copy code");
    btn.addEventListener("click", () => copyText(code.innerText, btn));
    wrap.appendChild(btn);
  });

  document.querySelectorAll(".bibtex-copy").forEach((btn) => {
    btn.addEventListener("click", () => {
      const code = btn.closest(".bibtex-wrap")?.querySelector("code");
      if (code) copyText(code.innerText, btn);
    });
  });

  function copyText(text, btn) {
    if (!navigator.clipboard) return;
    navigator.clipboard.writeText(text).then(() => {
      const prev = btn.textContent;
      btn.textContent = "Copied";
      setTimeout(() => {
        btn.textContent = prev;
      }, 1600);
    }).catch(() => {});
  }
})();
