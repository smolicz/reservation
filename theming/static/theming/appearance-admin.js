"use strict";
// Appearance page: ready-made styles, a colour picker and a live preview.
// The form works without this script; it only adds conveniences.
(function () {
  const script = document.currentScript;
  const form = document.getElementById("appearance_form");
  if (!form) {
    return;
  }
  const names = ["accent", "background", "font", "corners"];
  const fields = {};
  for (const name of names) {
    fields[name] = form.elements.namedItem(name);
  }
  if (names.some((name) => !fields[name])) {
    return;
  }
  const frames = document.querySelectorAll("iframe[data-preview-mode]");
  const sixDigits = /^#[0-9a-f]{6}$/i;
  let timer = null;

  function reloadPreviews() {
    clearTimeout(timer);
    for (const frame of frames) {
      const params = new URLSearchParams();
      for (const name of names) {
        params.set(name, fields[name].value);
      }
      params.set("mode", frame.dataset.previewMode);
      frame.src = frame.dataset.previewUrl + "?" + params.toString();
    }
  }

  function reloadSoon() {
    clearTimeout(timer);
    timer = setTimeout(reloadPreviews, 300);
  }

  const accent = fields.accent;
  const picker = document.createElement("input");
  picker.type = "color";
  picker.className = "appearance-picker";
  picker.setAttribute("aria-label", script.dataset.pickerLabel);

  function syncPicker() {
    const value = accent.value.trim();
    if (sixDigits.test(value)) {
      picker.value = value.toLowerCase();
    }
  }

  syncPicker();
  accent.insertAdjacentElement("afterend", picker);
  picker.addEventListener("input", function () {
    accent.value = picker.value;
    reloadSoon();
  });
  accent.addEventListener("input", syncPicker);

  for (const name of names) {
    fields[name].addEventListener("input", reloadSoon);
    fields[name].addEventListener("change", reloadSoon);
  }

  const presets = document.getElementById("appearance-presets");
  if (presets) {
    for (const button of presets.querySelectorAll("button[data-accent]")) {
      button.addEventListener("click", function () {
        for (const name of names) {
          fields[name].value = button.dataset[name];
        }
        syncPicker();
        reloadPreviews();
      });
    }
    presets.hidden = false;
  }
})();
