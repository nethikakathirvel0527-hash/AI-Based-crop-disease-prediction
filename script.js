const leafImage = document.getElementById("leafImage");
const preview = document.getElementById("preview");
const analyzeBtn = document.getElementById("analyzeBtn");
const uploadMessage = document.getElementById("uploadMessage");

let selectedImage = null;

// Image upload and preview
leafImage.addEventListener("change", function () {

    const file = this.files[0];

    if (!file) {
        return;
    }

    if (!file.type.startsWith("image/")) {
        uploadMessage.textContent = "Please select a valid image!";
        preview.style.display = "none";
        selectedImage = null;
        return;
    }

    selectedImage = file;

    const reader = new FileReader();

    reader.onload = function (event) {
        preview.src = event.target.result;
        preview.style.display = "block";

        uploadMessage.textContent =
            "✓ Leaf image uploaded successfully!";
    };

    reader.readAsDataURL(file);
});

// Analyze button
analyzeBtn.addEventListener("click", function () {

    if (!selectedImage) {
        uploadMessage.textContent =
            "Please upload a leaf image first!";
        return;
    }

    uploadMessage.textContent =
        "Image ready! AI prediction will be connected in the next step.";

});