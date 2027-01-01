(function () {
  const toggle = document.getElementById("menuToggle");
  const sidebar = document.getElementById("sidebar");
  if (toggle && sidebar) {
    toggle.addEventListener("click", function () {
      sidebar.classList.toggle("open");
    });
    document.addEventListener("click", function (event) {
      if (window.innerWidth <= 760 && sidebar.classList.contains("open") &&
          !sidebar.contains(event.target) && !toggle.contains(event.target)) {
        sidebar.classList.remove("open");
      }
    });
  }

  const themeToggle = document.getElementById("themeToggle");
  if (themeToggle) {
    const setTheme = function (theme) {
      const selectedTheme = theme === "light" ? "light" : "dark";
      document.documentElement.dataset.theme = selectedTheme;
      themeToggle.setAttribute("aria-checked", String(selectedTheme === "light"));
      themeToggle.setAttribute("aria-label", `${selectedTheme} theme selected`);
      themeToggle.title = `${selectedTheme === "light" ? "Light" : "Dark"} theme selected`;
    };

    setTheme(document.documentElement.dataset.theme);
    themeToggle.addEventListener("click", function () {
      const nextTheme = themeToggle.getAttribute("aria-checked") === "true" ? "dark" : "light";
      setTheme(nextTheme);
      try {
        localStorage.setItem("custom-admin-theme", nextTheme);
      } catch (_) {
        // The selected theme still applies for this page if storage is unavailable.
      }
    });
  }
})();
