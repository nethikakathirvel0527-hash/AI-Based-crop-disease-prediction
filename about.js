document.addEventListener("DOMContentLoaded", () => {
    const cards = document.querySelectorAll(".panel .card");
    if (!cards.length) return;

    cards[0].classList.add("is-active");
    cards.forEach((card) => {
        card.addEventListener("click", () => {
            cards.forEach((c) => c.classList.remove("is-active"));
            card.classList.add("is-active");
        });
    });
});