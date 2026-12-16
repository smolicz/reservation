"use strict";
// Appearance page extras; the form works without them.
(function () {
  const script = document.currentScript;
  const form = document.getElementById("appearance_form");
  if (!form) {
    return;
  }
  const names = ["accent", "background", "font", "corners", "header"];
  const fields = Object.fromEntries(names.map((name) => [name, form.elements.namedItem(name)]));
  if (names.some((name) => !fields[name]) || !form.elements.logo_upload) {
    return;
  }
  const frames = document.querySelectorAll("iframe[data-preview-mode]");
  const sixDigits = /^#[0-9a-f]{6}$/i;
  let timer = null;

  function reloadPreviews() {
    clearTimeout(timer);
    for (const frame of frames) {
      const params = new URLSearchParams(names.map((name) => [name, fields[name].value]));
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
  accent.after(picker);
  picker.addEventListener("input", function () {
    accent.value = picker.value;
    reloadSoon();
  });
  accent.addEventListener("input", syncPicker);

  // Up to five main colours of a logo, as "#rrggbb", most common first.
  function logoColours(img) {
    const context = document.createElement("canvas").getContext("2d");
    context.canvas.width = context.canvas.height = 64;
    // No smoothing: blending thin strokes with the white around them gives paler colours.
    context.imageSmoothingEnabled = false;
    context.drawImage(img, 0, 0, 64, 64);
    const data = context.getImageData(0, 0, 64, 64).data;
    const buckets = {};
    let counted = 0;
    for (let i = 0; i < data.length; i += 4) {
      const [r, g, b, alpha] = data.slice(i, i + 4);
      const [hi, lo] = [Math.max(r, g, b) / 255, Math.min(r, g, b) / 255];
      const light2 = hi + lo; // twice the HSL lightness
      // Skip see-through pixels, near-black and near-white, and greys (saturation below 0.25).
      if (alpha < 200 || light2 < 0.24 || light2 > 1.84 || hi - lo < 0.25 * (1 - Math.abs(light2 - 1))) {
        continue;
      }
      counted++;
      // Hue in 15-degree steps (0-23), and three lightness bands.
      const hue = (Math.atan2(1.732 * (g - b), 2 * r - g - b) * 12) / Math.PI + 24;
      const key = Math.floor(hue % 24) * 3 + (light2 < 0.8 ? 0 : light2 < 1.3 ? 1 : 2);
      const sum = (buckets[key] = buckets[key] || [key, 0, 0, 0, 0]);
      [1, r, g, b].forEach((v, k) => (sum[k + 1] += v));
    }
    const kept = [];
    for (const bucket of Object.values(buckets).sort((a, b) => b[1] - a[1])) {
      // Drop small shares (soft edges of a shape) and near-repeats: same lightness band, hue one step away.
      if (bucket[1] >= counted / 20 && !kept.some(([key]) => key % 3 === bucket[0] % 3 && (Math.abs(key - bucket[0]) + 3) % 72 <= 6)) {
        kept.push(bucket);
      }
    }
    return kept.slice(0, 5).map(([, n, ...rgb]) => "#" + rgb.map((v) => Math.round(v / n).toString(16).padStart(2, "0")).join(""));
  }

  const upload = form.elements.logo_upload;
  let row;
  let token = 0;

  function showSwatches(colours) {
    row?.remove();
    if (colours.length) {
      row = document.createElement("div");
      row.className = "appearance-logo-colours";
      row.append(script.dataset.swatchesLabel);
      for (const colour of colours) {
        const swatch = row.appendChild(document.createElement("button"));
        swatch.type = "button";
        swatch.style.background = colour;
        swatch.setAttribute("aria-label", script.dataset.swatchLabel.replace("%s", colour));
        swatch.onclick = () => {
          accent.value = colour;
          syncPicker();
          reloadPreviews();
        };
      }
      picker.after(row);
    }
  }

  function logoChosen() {
    const file = upload.files[0];
    const url = file ? URL.createObjectURL(file) : script.dataset.logoUrl;
    const mine = ++token;
    const img = new Image();
    img.src = url || "";
    img.decode()
      .then(() => mine === token && showSwatches(logoColours(img)))
      .catch(() => mine === token && showSwatches([]))
      .finally(() => file && URL.revokeObjectURL(url));
  }

  upload.onchange = logoChosen;
  logoChosen();

  function fit(frame) {
    try {
      frame.style.blockSize = Math.ceil(frame.contentDocument.documentElement.getBoundingClientRect().height) + "px";
    } catch {}
  }

  for (const frame of document.querySelectorAll("iframe[data-fit-height]")) {
    frame.onload = () => fit(frame);
    addEventListener("load", () => fit(frame));
    addEventListener("resize", () => fit(frame));
  }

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
