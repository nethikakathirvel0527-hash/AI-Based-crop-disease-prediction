document.addEventListener("DOMContentLoaded", () => {
    const form = document.getElementById("contactForm");
    const statusBox = document.getElementById("contactStatus");
    if (!form) return;

    form.addEventListener("submit", (e) => {
        const name = document.getElementById("name")?.value.trim() || "";
        const email = document.getElementById("email")?.value.trim() || "";
        const message = document.getElementById("message")?.value.trim() || "";

        if (!name || !email || !message) {
            e.preventDefault();
            if (statusBox) {
                statusBox.textContent = "Please fill in all fields.";
                statusBox.classList.add("is-error");
            }
            return;
        }

        if (statusBox) {
            statusBox.classList.remove("is-error");
            statusBox.textContent = "Sending message...";
        }
    });
});

