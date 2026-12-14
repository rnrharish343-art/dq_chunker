const textInput = document.querySelector("#source-text");
const fileInput = document.querySelector("#pdf-file");
const dropzone = document.querySelector("#dropzone");
const fileName = document.querySelector("#file-name");
const sizeInput = document.querySelector("#chunk-size");
const overlapInput = document.querySelector("#overlap");
const runButton = document.querySelector("#run-chunker");
const statusMessage = document.querySelector("#status-message");
const chunkList = document.querySelector("#chunk-list");
const totalChunks = document.querySelector("#total-chunks");
const resultSettings = document.querySelector("#result-settings");
const emptyResults = document.querySelector("#results-empty");
const copyAllButton = document.querySelector("#copy-all");
const characterCount = document.querySelector("#character-count");
const sourceTabs = [...document.querySelectorAll(".source-tab")];
const sourcePanels = [...document.querySelectorAll(".source-panel")];
const sampleButton = document.querySelector("#load-sample");

let activeMode = "text";
let currentChunks = [];

const sampleText =
  "A useful chunk is more than a slice of text. It keeps a complete idea together, " +
  "preserves enough neighboring context, and carries the coordinates needed to " +
  "trace the information back to its source. That structure makes retrieval more " +
  "reliable and makes downstream review easier.";

if (window.gsap && !window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
  window.gsap.from(".hero-reveal", {
    y: 18,
    opacity: 0,
    duration: 0.8,
    stagger: 0.11,
    ease: "power2.out",
    delay: 0.12,
  });

  const revealObserver = new IntersectionObserver((entries, observer) => {
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      window.gsap.fromTo(
        entry.target,
        { y: 18, opacity: 0 },
        { y: 0, opacity: 1, duration: 0.65, ease: "power2.out", clearProps: "transform" },
      );
      observer.unobserve(entry.target);
    }
  }, { threshold: 0.12 });

  document.querySelectorAll(".reveal").forEach((element) => revealObserver.observe(element));

  if (window.matchMedia("(pointer: fine)").matches) {
    document.querySelectorAll(".depth-card").forEach((card) => {
      card.addEventListener("pointerenter", () => {
        window.gsap.to(card, { y: -4, duration: 0.24, ease: "power2.out" });
      });
      card.addEventListener("pointerleave", () => {
        window.gsap.to(card, { y: 0, duration: 0.34, ease: "power2.out" });
      });
    });
  }
}

function setStatus(message, isError = false) {
  statusMessage.textContent = message;
  statusMessage.classList.toggle("is-error", isError);
}

function setMode(mode) {
  activeMode = mode;
  sourceTabs.forEach((tab) => {
    const selected = tab.dataset.mode === mode;
    tab.classList.toggle("is-active", selected);
    tab.setAttribute("aria-pressed", String(selected));
  });
  sourcePanels.forEach((panel) => {
    panel.classList.toggle("is-hidden", panel.dataset.panel !== mode);
  });
  setStatus("");
}

sourceTabs.forEach((tab) => {
  tab.addEventListener("click", () => setMode(tab.dataset.mode));
});

textInput.addEventListener("input", () => {
  characterCount.textContent = `${textInput.value.length} characters`;
});

sampleButton.addEventListener("click", () => {
  textInput.value = sampleText;
  textInput.dispatchEvent(new Event("input"));
  textInput.focus();
});

function updateSelectedFile(file) {
  if (!file) return;
  fileName.textContent = file.name;
  setStatus("");
}

dropzone.addEventListener("click", () => fileInput.click());
fileInput.addEventListener("change", () => updateSelectedFile(fileInput.files[0]));

for (const eventName of ["dragenter", "dragover"]) {
  dropzone.addEventListener(eventName, (event) => {
    event.preventDefault();
    dropzone.classList.add("is-dragging");
  });
}

for (const eventName of ["dragleave", "drop"]) {
  dropzone.addEventListener(eventName, (event) => {
    event.preventDefault();
    dropzone.classList.remove("is-dragging");
  });
}

dropzone.addEventListener("drop", (event) => {
  const [file] = event.dataTransfer.files;
  if (!file) return;
  fileInput.files = event.dataTransfer.files;
  updateSelectedFile(file);
});

function getSettings() {
  const chunkSize = Number(sizeInput.value);
  const overlap = Number(overlapInput.value);
  if (!Number.isInteger(chunkSize) || chunkSize <= 0) {
    throw new Error("Chunk size must be a whole number greater than zero.");
  }
  if (!Number.isInteger(overlap) || overlap < 0) {
    throw new Error("Overlap must be a whole number of zero or more.");
  }
  if (overlap >= chunkSize) {
    throw new Error("Overlap must be smaller than chunk size.");
  }
  return { chunkSize, overlap };
}

async function readResponse(response) {
  const body = await response.json();
  if (!response.ok) {
    const detail = typeof body.detail === "string" ? body.detail : "The request could not be completed.";
    throw new Error(detail);
  }
  return body;
}

async function runTextRequest(settings) {
  const text = textInput.value;
  if (!text.trim()) throw new Error("Add some text before generating chunks.");

  const response = await fetch("/chunk", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      text,
      chunk_size: settings.chunkSize,
      overlap: settings.overlap,
    }),
  });
  return readResponse(response);
}

async function runPdfRequest(settings) {
  const file = fileInput.files[0];
  if (!file) throw new Error("Choose a PDF file before generating chunks.");

  const formData = new FormData();
  formData.append("file", file);
  const query = new URLSearchParams({
    chunk_size: String(settings.chunkSize),
    overlap: String(settings.overlap),
  });
  const response = await fetch(`/chunk/pdf?${query}`, {
    method: "POST",
    body: formData,
  });
  return readResponse(response);
}

function setLoading(isLoading) {
  runButton.disabled = isLoading;
  runButton.classList.toggle("is-loading", isLoading);
  runButton.querySelector(".run-label").textContent = isLoading ? "Processing source..." : "Generate chunks";
  runButton.setAttribute("aria-busy", String(isLoading));
}

runButton.addEventListener("click", async () => {
  setStatus("");
  let settings;
  try {
    settings = getSettings();
  } catch (error) {
    setStatus(error.message, true);
    return;
  }

  setLoading(true);
  try {
    const result = activeMode === "text"
      ? await runTextRequest(settings)
      : await runPdfRequest(settings);
    renderResults(result);
    setStatus(result.total_chunks === 0
      ? "No extractable text was found. Try another source."
      : `Ready. ${result.total_chunks} chunk${result.total_chunks === 1 ? "" : "s"} created.`);
  } catch (error) {
    setStatus(error.message || "Something went wrong while processing the source.", true);
  } finally {
    setLoading(false);
  }
});

function makeBadge(text, extraClass = "") {
  const badge = document.createElement("span");
  badge.className = `chunk-badge ${extraClass}`.trim();
  badge.textContent = text;
  return badge;
}

function renderChunk(chunk, index) {
  const card = document.createElement("article");
  card.className = "chunk-card";
  card.style.animationDelay = `${Math.min(index * 45, 360)}ms`;

  const top = document.createElement("div");
  top.className = "chunk-card-top";
  const badges = document.createElement("div");
  badges.className = "chunk-badges";
  badges.append(makeBadge(`CHUNK ${chunk.chunk_id}`));
  badges.append(makeBadge(`CHARS ${chunk.start_index}-${chunk.end_index}`));
  if (Number.isInteger(chunk.page_number)) {
    badges.append(makeBadge(`PAGE ${chunk.page_number}`, "page-badge"));
  }

  const copyButton = document.createElement("button");
  copyButton.className = "copy-chunk";
  copyButton.type = "button";
  copyButton.textContent = "Copy";
  copyButton.setAttribute("aria-label", `Copy chunk ${chunk.chunk_id}`);
  copyButton.addEventListener("click", () => copyText(chunk.text, `Chunk ${chunk.chunk_id} copied.`));
  top.append(badges, copyButton);

  const text = document.createElement("p");
  text.className = "chunk-text";
  text.textContent = chunk.text;
  card.append(top, text);
  return card;
}

function renderResults(result) {
  currentChunks = result.chunks;
  totalChunks.textContent = String(result.total_chunks);
  resultSettings.textContent = `Size ${result.chunk_size} / overlap ${result.overlap}`;
  const fragment = document.createDocumentFragment();
  result.chunks.forEach((chunk, index) => {
    fragment.append(renderChunk(chunk, index));
  });
  chunkList.replaceChildren(fragment);
  emptyResults.classList.toggle("is-hidden", result.chunks.length > 0);
  if (result.chunks.length === 0) {
    emptyResults.querySelector("strong").textContent = "No text to display";
    emptyResults.querySelector("p").textContent = "This source did not contain extractable text.";
  } else {
    emptyResults.querySelector("strong").textContent = "Your results will land here";
    emptyResults.querySelector("p").textContent = "Choose text or a PDF, set your chunk size, and run the engine.";
  }
  copyAllButton.disabled = result.chunks.length === 0;
}

async function copyText(text, successMessage) {
  try {
    await navigator.clipboard.writeText(text);
    setStatus(successMessage);
  } catch {
    setStatus("Clipboard access is unavailable in this browser.", true);
  }
}

copyAllButton.addEventListener("click", () => {
  const combinedText = currentChunks.map((chunk) => chunk.text).join("\n\n");
  copyText(combinedText, "All chunks copied.");
});
