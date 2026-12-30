document.addEventListener("DOMContentLoaded", () => {
    const dropZone = document.getElementById("dropZone");
    const leafInput = document.getElementById("leafInput");
    const browseBtn = document.getElementById("browseBtn");
    const previewBox = document.getElementById("previewBox");
    const previewImg = document.getElementById("previewImg");
    const fileName = document.getElementById("fileName");

    if (!dropZone || !leafInput) return;

    function showPreview(file) {
        if (!file) return;
        const reader = new FileReader();
        reader.onload = (e) => {
            if (previewImg) previewImg.src = e.target.result;
            if (fileName) fileName.textContent = file.name;
            if (previewBox) previewBox.classList.remove("hidden");
        };
        reader.readAsDataURL(file);
    }

    if (browseBtn) {
        browseBtn.addEventListener("click", (e) => {
            e.stopPropagation();
            leafInput.click();
        });
    }

    dropZone.addEventListener("click", () => leafInput.click());

    leafInput.addEventListener("change", () => {
        if (leafInput.files.length) showPreview(leafInput.files[0]);
    });

    dropZone.addEventListener("dragover", (e) => {
        e.preventDefault();
        dropZone.classList.add("dragover");
    });

    dropZone.addEventListener("dragleave", () => {
        dropZone.classList.remove("dragover");
    });

    dropZone.addEventListener("drop", (e) => {
        e.preventDefault();
        dropZone.classList.remove("dragover");
        if (e.dataTransfer.files.length) {
            leafInput.files = e.dataTransfer.files;
            showPreview(e.dataTransfer.files[0]);
        }
    });
});