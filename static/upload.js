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

const openCameraBtn = document.getElementById("openCameraBtn");
const capturePhotoBtn = document.getElementById("capturePhotoBtn");
const cameraFallbackFile = document.getElementById("cameraFallbackFile");
const video = document.getElementById("cameraPreview");
const canvas = document.getElementById("cameraCanvas");
let cameraStream = null;

function stopCamera() {
  cameraStream?.getTracks().forEach((track) => track.stop());
  cameraStream = null;
  if (video) video.hidden = true;
  if (capturePhotoBtn) capturePhotoBtn.hidden = true;
}

function attachCapturedFile(file) {
  if (!leafInput) return;
  const dt = new DataTransfer();
  dt.items.add(file);
  leafInput.files = dt.files;
  leafInput.dispatchEvent(new Event("change", { bubbles: true }));
}

openCameraBtn?.addEventListener("click", async (e) => {
  e.stopPropagation();
  try {
    cameraStream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: { ideal: "environment" } },
      audio: false
    });
    video.srcObject = cameraStream;
    video.hidden = false;
    capturePhotoBtn.hidden = false;
  } catch {
    cameraFallbackFile?.click();
  }
});

capturePhotoBtn?.addEventListener("click", (e) => {
  e.stopPropagation();
  if (!video || !canvas) return;
  canvas.width = video.videoWidth || 640;
  canvas.height = video.videoHeight || 480;
  canvas.getContext("2d").drawImage(video, 0, 0);

  canvas.toBlob((blob) => {
    if (!blob) return;
    const file = new File([blob], "live_leaf.jpg", { type: "image/jpeg" });
    attachCapturedFile(file);
    stopCamera();
  }, "image/jpeg", 0.9);
});

cameraFallbackFile?.addEventListener("change", () => {
  const file = cameraFallbackFile.files?.[0];
  if (file) attachCapturedFile(file);
});
