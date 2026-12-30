function printReport() {
    window.print();
}

document.addEventListener("DOMContentLoaded", () => {
    const printBtn = document.querySelector(".btn-lime");
    if (printBtn && !printBtn.getAttribute("onclick")) {
        printBtn.addEventListener("click", printReport);
    }
});