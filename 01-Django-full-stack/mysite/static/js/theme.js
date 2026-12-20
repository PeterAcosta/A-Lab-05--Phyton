(() => {
    const root = document.documentElement;
    root.classList.add("js");

    const themeButton = document.querySelector("#theme");
    const themeKey = root.dataset.brand.toLowerCase() + "-theme";
    function applyTheme(theme) {
        root.dataset.theme = theme;
        themeButton.setAttribute("aria-pressed", String(theme === "dark"));
        themeButton.title = theme === "dark" ? "Switch to light mode" : "Switch to dark mode";
    }

    try {
        const savedTheme = localStorage.getItem(themeKey);
        const previousTheme = localStorage.getItem("nexo-theme");
        applyTheme(savedTheme || previousTheme || "light");
        if (!savedTheme && previousTheme) localStorage.setItem(themeKey, previousTheme);
    } catch {
        applyTheme("light");
    }
    themeButton.addEventListener("click", () => {
        applyTheme(root.dataset.theme === "dark" ? "light" : "dark");
        try {
            localStorage.setItem(themeKey, root.dataset.theme);
        } catch {
            // Storage can be disabled in private browsing.
        }
    });
})();
