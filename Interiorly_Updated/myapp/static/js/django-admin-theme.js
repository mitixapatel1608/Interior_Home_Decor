(function () {
  const switchButton = document.getElementById("adminThemeSwitch");
  if (!switchButton) return;

  function applyTheme(theme, savePreference) {
    const selectedTheme = theme === "light" ? "light" : "dark";
    document.documentElement.dataset.theme = selectedTheme;
    switchButton.setAttribute("aria-checked", String(selectedTheme === "light"));
    switchButton.setAttribute("aria-label", `${selectedTheme} theme selected`);
    switchButton.title = `${selectedTheme === "light" ? "Light" : "Dark"} theme selected`;

    if (savePreference) {
      try {
        localStorage.setItem("custom-admin-theme", selectedTheme);
      } catch (_) {
        // The selection still applies for this page when browser storage is disabled.
      }
    }
  }

  let savedTheme = "dark";
  try {
    savedTheme = localStorage.getItem("custom-admin-theme") || "dark";
  } catch (_) {
    // Keep the dark default if browser storage is disabled.
  }
  applyTheme(savedTheme, false);

  switchButton.addEventListener("click", function () {
    applyTheme(switchButton.getAttribute("aria-checked") === "true" ? "dark" : "light", true);
  });
})();
