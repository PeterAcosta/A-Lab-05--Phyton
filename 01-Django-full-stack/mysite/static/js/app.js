const root = document.documentElement;
const compact = matchMedia("(max-width: 1023px)");
const navButton = document.querySelector("#toggle-nav");
const sidebar = document.querySelector("#sidebar");
const shell = document.querySelector(".shell");

function setNavigation(open) {
    root.classList.toggle("nav-hidden", !open);
    root.classList.toggle("nav-open", open && compact.matches);
    navButton.setAttribute("aria-expanded", String(open));
    shell.inert = open && compact.matches;
    if (shell.inert) sidebar.querySelector(".close-nav").focus();
}

function closeNavigation() {
    setNavigation(false);
    navButton.focus();
}

setNavigation(!compact.matches);
compact.addEventListener("change", () => setNavigation(!compact.matches));
navButton.addEventListener("click", () => setNavigation(root.classList.contains("nav-hidden")));
document.querySelectorAll("[data-close-nav]").forEach(button => {
    button.addEventListener("click", closeNavigation);
});

const help = document.querySelector("#help");
function openHelp() {
    if (shell.inert) closeNavigation();
    help?.showModal();
}
document.querySelector("#open-help")?.addEventListener("click", openHelp);
document.querySelectorAll("[data-dismiss]").forEach(button => {
    button.addEventListener("click", () => button.closest(".message").remove());
});

document.addEventListener("keydown", event => {
    if (event.defaultPrevented || event.ctrlKey || event.metaKey || event.altKey || help?.open) return;
    if (event.key === "Escape" && shell.inert) closeNavigation();
    if (event.target.matches("input, textarea, select, [contenteditable]")) return;
    if (event.key === "?") openHelp();
});

// Display dates in the browser's time zone. Django provides the fallback.
const dates = {
    long: new Intl.DateTimeFormat(root.lang, { dateStyle: "long" }),
    withTime: new Intl.DateTimeFormat(root.lang, { dateStyle: "medium", timeStyle: "short" }),
    short: new Intl.DateTimeFormat(root.lang, { dateStyle: "medium" }),
};
document.querySelectorAll("time[data-date]").forEach(element => {
    element.textContent = dates[element.dataset.date].format(new Date(element.dateTime));
});
