(() => {
    const form = document.getElementById("faker-form");
    const samples = JSON.parse(document.getElementById("faker-samples").textContent);
    const preview = document.getElementById("faker-sample");
    const profiles = document.getElementById("faker-profiles");
    const results = document.getElementById("faker-results");
    const button = form.querySelector("[data-generate]");

    function updatePreview() {
        const locale = form.elements.locale.value;
        const count = Number(form.elements.count.value);
        const examples = (samples[locale] || []).slice(0, count);
        document.getElementById("faker-region").textContent = locale;
        profiles.replaceChildren();
        for (const user of examples) {
            const row = document.createElement("li");
            const initials = document.createElement("span");
            initials.className = "initials";
            initials.setAttribute("aria-hidden", "true");
            initials.textContent = user.first_name[0] + user.last_name[0];
            const details = document.createElement("div");
            const name = document.createElement("strong");
            name.textContent = user.first_name + " " + user.last_name;
            const email = document.createElement("span");
            email.textContent = user.email;
            details.append(name, email);
            row.append(initials, details);
            profiles.append(row);
        }
        if (button) {
            button.querySelector("span").textContent = count ? "Generate " + count + (count === 1 ? " user" : " users") : "Generate users";
        }
    }

    updatePreview();
    if (results && matchMedia("(max-width: 800px)").matches) {
        results.scrollIntoView({ block: "start" });
    }
    form.addEventListener("change", () => {
        if (results) results.hidden = true;
        preview.hidden = false;
        updatePreview();
    });
    if (button) {
        form.addEventListener("submit", () => {
            button.disabled = true;
            button.querySelector("span").textContent = "Generating…";
        });
        window.addEventListener("pageshow", () => {
            button.disabled = false;
            updatePreview();
        });
    }
})();
