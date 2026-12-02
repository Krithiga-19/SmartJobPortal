document.addEventListener("DOMContentLoaded", () => {
  const menu = document.getElementById("menuBtn");
  const nav = document.getElementById("mainNav");

  if (menu && nav) {
    menu.addEventListener("click", () => nav.classList.toggle("open"));
  }

  document.querySelectorAll(".show-pass").forEach((btn) => {
    btn.addEventListener("click", () => {
      const input = document.getElementById(btn.dataset.target);
      if (!input) return;
      input.type = input.type === "password" ? "text" : "password";
      btn.textContent = input.type === "password" ? "Show" : "Hide";
    });
  });

  document.querySelectorAll(".match-ring[data-score]").forEach((ring) => {
    const score = Math.max(0, Math.min(100, parseFloat(ring.dataset.score) || 0));
    ring.style.setProperty("--score", score);
  });

  document.querySelectorAll(".large-progress[data-score]").forEach((progress) => {
    const score = Math.max(0, Math.min(100, parseFloat(progress.dataset.score) || 0));
    const fill = progress.querySelector("span");
    if (fill) fill.style.width = `${score}%`;
  });
});

function confirmDelete() {
  return window.confirm("Are you sure you want to delete this item?");
}
