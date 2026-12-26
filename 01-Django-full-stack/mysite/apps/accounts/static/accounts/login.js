document.querySelectorAll(".reveal").forEach((reveal) => {
    const password = document.getElementById(reveal.getAttribute("aria-controls"));
    reveal.hidden = false;
    reveal.addEventListener("click", () => {
        const show = password.type === "password";
        password.type = show ? "text" : "password";
        reveal.setAttribute("aria-label", show ? "Hide password" : "Show password");
    });
});
