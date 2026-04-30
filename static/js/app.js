const uploadBox = document.getElementById("uploadBox");
const fileInput = document.getElementById("fileInput");
const uploadBtn = document.getElementById("uploadBtn");
const downloadBtn = document.getElementById("downloadBtn");
const resetBtn = document.getElementById("resetBtn");

const filesList = document.getElementById("filesList");
const fileCount = document.getElementById("fileCount");

const progressSection = document.getElementById("progressSection");
const resultsSection = document.getElementById("resultsSection");
const errorSection = document.getElementById("errorSection");
const errorText = document.getElementById("errorText");
const loginNavBtn = document.getElementById("loginNavBtn");
const projectsList = document.getElementById("projectsList");

let selectedFiles = [];

// Check API when page loads
window.addEventListener("load", async () => {
    try {
        const response = await fetch("/api/health");
        if (!response.ok) {
            showError(`Server health check failed (${response.status}).`);
        }
    } catch (error) {
        showError("Cannot connect to the server. Make sure FastAPI is running.");
    }
});

// Open folder picker
uploadBox.addEventListener("click", () => fileInput.click());
uploadBox.addEventListener("keydown", (event) => {
    if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        fileInput.click();
    }
});

// Folder/file selection
fileInput.addEventListener("change", (event) => {
    const files = Array.from(event.target.files || []);
    selectedFiles = files.filter(file => file.type.startsWith("image/"));
    hideMessages();
    updateFilesList();
});

// Drag and drop for image files
uploadBox.addEventListener("dragover", (event) => {
    event.preventDefault();
    uploadBox.classList.add("drag-over");
});

if (loginNavBtn) {
    loginNavBtn.addEventListener("click", () => {
        window.location.href = "/login";
    });
}

uploadBox.addEventListener("dragleave", () => {
    uploadBox.classList.remove("drag-over");
});

uploadBox.addEventListener("drop", (event) => {
    event.preventDefault();
    uploadBox.classList.remove("drag-over");

    const files = Array.from(event.dataTransfer.files || []);
    selectedFiles = files.filter(file => file.type.startsWith("image/"));

    hideMessages();
    updateFilesList();
});

uploadBtn.addEventListener("click", handleUpload);
downloadBtn.addEventListener("click", handleDownload);
resetBtn.addEventListener("click", resetUI);

function updateFilesList() {
    if (selectedFiles.length === 0) {
        filesList.innerHTML = '<p class="empty-state">No images selected yet</p>';
        fileCount.textContent = "No files selected yet";
        uploadBtn.disabled = true;
        return;
    }

    uploadBtn.disabled = false;
    fileCount.textContent = `${selectedFiles.length} image${selectedFiles.length === 1 ? "" : "s"} selected`;

    filesList.innerHTML = selectedFiles.map((file, index) => {
        const relativePath = file.webkitRelativePath || file.name;
        const fileSizeMB = (file.size / 1024 / 1024).toFixed(2);

        queueThumbnailLoad(file, index);

        return `
            <div class="file-item">
                <img class="file-icon" data-file-index="${index}" src="" alt="${escapeHtml(file.name)} preview">
                <div class="file-info">
                    <div class="file-name">${escapeHtml(file.name)}</div>
                    <div class="file-meta">${escapeHtml(relativePath)}</div>
                    <div class="file-size">${fileSizeMB} MB</div>
                </div>
            </div>
        `;
    }).join("");
}

function queueThumbnailLoad(file, index) {
    const reader = new FileReader();

    reader.onload = (event) => {
        const thumbnail = document.querySelector(`[data-file-index="${index}"]`);
        if (thumbnail) {
            thumbnail.src = event.target.result;
        }
    };

    reader.readAsDataURL(file);
}

async function handleUpload() {
    if (selectedFiles.length === 0) {
        showError("Please choose a folder or select some image files first.");
        return;
    }

    setButtonLoading(uploadBtn, true);
    progressSection.style.display = "block";
    resultsSection.style.display = "none";
    errorSection.style.display = "none";

    try {
        const formData = new FormData();

        for (const file of selectedFiles) {
            formData.append("files", file, file.webkitRelativePath || file.name);
        }

        const response = await fetch("/api/upload", {
            method: "POST",
            body: formData
        });

        let data = null;
        try {
            data = await response.json();
        } catch (_) {
            data = null;
        }

        if (!response.ok) {
            throw new Error(data?.detail || `Upload failed with status ${response.status}`);
        }

        progressSection.style.display = "none";
        resultsSection.style.display = "block";
        errorSection.style.display = "none";

        loadProjects();

        resultsSection.scrollIntoView({ behavior: "smooth", block: "nearest" });
    } catch (error) {
        showError(error.message || "Upload failed.");
    } finally {
        setButtonLoading(uploadBtn, false);
        progressSection.style.display = "none";
    }
}

async function loadProjects() {
    try {
        const response = await fetch("/api/projects");

        if (!response.ok) {
            return;
        }

        const projects = await response.json();

        if (projects.length === 0) {
            projectsList.innerHTML = '<p class="empty-state">No saved projects yet</p>';
            return;
        }

        projectsList.innerHTML = projects.map(project => `
            <div class="file-item">
                <div class="file-info">
                    <div class="file-name">${escapeHtml(project.name)}</div>
                    <div class="file-meta">${escapeHtml(project.created_at)}</div>
                </div>

                <button class="btn btn-success" onclick="downloadProject('${project.name}')">
                    Download
                </button>

                <button class="btn btn-secondary" onclick="renameProject('${project.name}')">
                    Rename
                </button>
            </div>
        `).join("");

    } catch (error) {
        console.error("Could not load projects:", error);
    }
}

async function renameProject(oldName) {
    const newName = prompt("Enter new project name:");

    if (!newName || newName.trim() === "") {
        return;
    }

    try {
        const formData = new FormData();
        formData.append("old_name", oldName);
        formData.append("new_name", newName);

        const response = await fetch("/api/rename-project", {
            method: "POST",
            body: formData
        });

        let data = null;
        try {
            data = await response.json();
        } catch (_) {}

        if (!response.ok) {
            throw new Error(data?.detail || "Rename failed.");
        }

        await loadProjects();

    } catch (error) {
        alert(error.message || "Rename failed.");
    }
}

function downloadProject(projectName) {
    window.location.href = `/api/download/${projectName}`;
}

async function handleDownload() {
    setButtonLoading(downloadBtn, true);

    try {
        const response = await fetch("/api/download");

        if (!response.ok) {
            let message = `Download failed with status ${response.status}`;
            try {
                const data = await response.json();
                message = data?.detail || message;
            } catch (_) {}
            throw new Error(message);
        }

        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);

        const a = document.createElement("a");
        a.href = url;
        a.download = "sorted_images.zip";
        document.body.appendChild(a);
        a.click();
        a.remove();

        window.URL.revokeObjectURL(url);
    } catch (error) {
        showError(error.message || "Download failed.");
    } finally {
        setButtonLoading(downloadBtn, false);
    }
}

function resetUI() {
    selectedFiles = [];
    fileInput.value = "";
    uploadBtn.disabled = true;

    filesList.innerHTML = '<p class="empty-state">No images selected yet</p>';
    fileCount.textContent = "No files selected yet";

    hideMessages();
    uploadBox.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

function hideMessages() {
    progressSection.style.display = "none";
    resultsSection.style.display = "none";
    errorSection.style.display = "none";
}

function showError(message) {
    progressSection.style.display = "none";
    resultsSection.style.display = "none";
    errorSection.style.display = "block";
    errorText.textContent = message;
    errorSection.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

function setButtonLoading(button, isLoading) {
    button.disabled = isLoading;

    const text = button.querySelector(".btn-text");
    const spinner = button.querySelector(".btn-spinner");

    if (text) {
        text.style.display = isLoading ? "none" : "inline";
    }

    if (spinner) {
        spinner.style.display = isLoading ? "inline-block" : "none";
    }
}

function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
}

// Initial state
resetUI();
loadProjects();