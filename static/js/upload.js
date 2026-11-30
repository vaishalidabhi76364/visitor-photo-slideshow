const photoInput = document.getElementById("photos");
const fileList = document.getElementById("file-list");
const form = document.getElementById("upload-form");
const submitButton = document.getElementById("submit-button");

photoInput.addEventListener("change", () => {
  const files = [...photoInput.files];
  if (files.length > 5) {
    alert("Please choose no more than five photos.");
    photoInput.value = "";
    fileList.textContent = "";
    return;
  }
  const invalid = files.find(file => file.size > 5 * 1024 * 1024);
  if (invalid) {
    alert(`${invalid.name} is larger than 5 MB.`);
    photoInput.value = "";
    fileList.textContent = "";
    return;
  }
  fileList.textContent = files.map(file => `${file.name} (${(file.size / 1024 / 1024).toFixed(2)} MB)`).join(" · ");
});

// XMLHttpRequest is used to provide upload progress while retaining normal multipart form handling.
form.addEventListener("submit", event => {
  event.preventDefault();
  if (!form.reportValidity()) return;
  const data = new FormData(form);
  const xhr = new XMLHttpRequest();
  const wrap = document.getElementById("progress-wrap");
  const bar = document.getElementById("progress-bar");
  const label = document.getElementById("progress-label");
  wrap.hidden = false;
  submitButton.disabled = true;
  xhr.open("POST", form.action);
  xhr.upload.addEventListener("progress", e => {
    if (e.lengthComputable) {
      const percent = Math.round(e.loaded / e.total * 100);
      bar.style.width = `${percent}%`;
      label.textContent = `Uploading… ${percent}%`;
    }
  });
  xhr.onload = () => {
    if (xhr.status >= 200 && xhr.status < 400) {
      window.location.href = "/upload?uploaded=1";
    } else {
      label.textContent = xhr.responseText || "Upload failed. Please try again.";
      submitButton.disabled = false;
    }
  };
  xhr.onerror = () => {
    label.textContent = "Network error. Please try again.";
    submitButton.disabled = false;
  };
  xhr.send(data);
});
