const search = document.querySelector("#search");
const filterButton = document.querySelector(".filter-toggle");
const filters = document.querySelector("#filters");
function setFilters(open) {
    filters.hidden = !open;
    filterButton.setAttribute("aria-expanded", String(open));
}
setFilters(filters.hasAttribute("data-active"));
filterButton.addEventListener("click", () => setFilters(filters.hidden));
search.form.elements.sort.addEventListener("change", () => search.form.requestSubmit());
search.addEventListener("search", () => {
    if (!search.value) search.form.requestSubmit();
});

document.addEventListener("keydown", event => {
    if (event.key !== "/" || event.ctrlKey || event.metaKey || event.altKey) return;
    if (event.target.matches("input, textarea, select, [contenteditable]") || document.querySelector("dialog[open]")) return;
    event.preventDefault();
    if (document.querySelector(".nav-open")) document.querySelector(".close-nav").click();
    search.focus();
});
