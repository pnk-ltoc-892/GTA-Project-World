// The download: one value in config.js decides
if (DOWNLOAD_URL) {
  const link = document.createElement("a");
  link.href = DOWNLOAD_URL;
  link.textContent = "Download Version 1.1";
  document.getElementById("get").replaceChildren(link);
}

// The line over the map
const slider = document.querySelector(".slider");
slider.querySelector("input").addEventListener("input", e => slider.style.setProperty("--at", e.target.value + "%"));

// Pictures open large on the page; without this script the links still open the picture itself
const large = document.getElementById("large");
for (const a of document.querySelectorAll("a.picture")) a.addEventListener("click", e => {
  if (!large.showModal) return;
  e.preventDefault();
  const shown = large.querySelector("img");
  shown.src = a.querySelector("img").currentSrc.includes("tall") ? a.querySelector("img").currentSrc : a.href;
  shown.alt = a.querySelector("img").alt;
  large.showModal();
});
large.addEventListener("click", e => { if (e.target.tagName !== "IMG") large.close(); });
