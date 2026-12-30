document.addEventListener("DOMContentLoaded", () => {
    const steps = document.querySelectorAll(".panel .card");
    if (!steps.length) return;

    steps[0].classList.add("step-active");
    steps.forEach((step) => {
        step.addEventListener("click", () => {
            steps.forEach((s) => s.classList.remove("step-active"));
            step.classList.add("step-active");
        });
    });
});
