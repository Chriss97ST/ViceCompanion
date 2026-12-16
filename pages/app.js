"use strict";

let language = localStorage.getItem("vc-language") === "de" ? "de" : "en";
let guard = localStorage.getItem("vc-spoiler-guard") !== "off";
let revealed = false;
const languageButton = document.querySelector("#language");
const spoilerButton = document.querySelector("#spoiler-toggle");

function render() {
  document.documentElement.lang = language;
  document.querySelectorAll("[data-lang]").forEach((element) => {
    element.hidden = element.dataset.lang !== language;
  });
  languageButton.textContent = language === "de" ? "EN" : "DE";
  languageButton.dataset.targetLanguage = language === "de" ? "en" : "de";
  languageButton.setAttribute("aria-label", language === "de" ? "Switch to English" : "Auf Deutsch wechseln");
  spoilerButton.textContent = language === "de"
    ? `Spoilerschutz: ${guard ? "AN" : "AUS"}`
    : `Spoiler protection: ${guard ? "ON" : "OFF"}`;
  spoilerButton.setAttribute("aria-pressed", String(guard));
  document.querySelector("#warning").hidden = !guard || revealed;
  document.querySelector("#guide-content").hidden = guard && !revealed;
}

languageButton.addEventListener("click", () => {
  language = language === "de" ? "en" : "de";
  localStorage.setItem("vc-language", language);
  render();
});
spoilerButton.addEventListener("click", () => {
  guard = !guard;
  revealed = false;
  localStorage.setItem("vc-spoiler-guard", guard ? "on" : "off");
  render();
});
document.querySelectorAll("#reveal-de, #reveal-en").forEach((button) => {
  button.addEventListener("click", () => {
    revealed = true;
    render();
  });
});
render();

if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("./sw.js").catch((error) => console.error("Service worker registration failed:", error));
}
