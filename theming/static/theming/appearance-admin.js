"use strict";
// Appearance page extras; the form works without them.
(function () {
  const script = document.currentScript;
  const frames = document.querySelectorAll("iframe[data-preview-mode]");
  let page = "home";
  // Without the look fields (view only) a page change keeps each preview's own address.
  let reloadPreviews = function () {
    for (const frame of frames) {
      if (!frame.hasAttribute("data-fit-height")) {
        const url = new URL(frame.src);
        url.searchParams.set("page", page);
        frame.src = url;
      }
    }
  };

  // The page switch: two buttons, not form fields, so nothing extra is posted.
  const pageSwitch = document.getElementById("appearance-page-switch");
  if (pageSwitch) {
    const buttons = pageSwitch.querySelectorAll("button[data-page]");
    for (const button of buttons) {
      button.addEventListener("click", function () {
        page = button.dataset.page;
        buttons.forEach((other) => other.setAttribute("aria-pressed", String(other === button)));
        reloadPreviews();
      });
    }
    pageSwitch.hidden = false;
  }

  const form = document.getElementById("appearance_form");
  if (!form) {
    return;
  }
  const names = ["accent", "background", "font", "corners", "header"];
  const looks = [...names, "pattern", "layout", "dark_mode"]; // ready-made styles carry none of these
  const fields = Object.fromEntries(looks.map((name) => [name, form.elements.namedItem(name)]));
  if (looks.some((name) => !fields[name]) || !form.elements.logo_upload) {
    return;
  }
  const sixDigits = /^#[0-9a-f]{6}$/i;
  const { club_name: clubName, welcome_text: welcome, cover_focus: focus, remove_cover: remove, cover_upload: coverUpload } = form.elements;
  let timer = null;
  let coverUrl = null; // object URL of the chosen cover file; it never leaves the browser

  function previewUrl(frame) {
    const params = new URLSearchParams(looks.map((name) => [name, fields[name].value]));
    params.set("mode", frame.dataset.previewMode);
    params.set("club_name", clubName.value);
    // The email preview (fit-height) takes only the look and the club name.
    if (!frame.hasAttribute("data-fit-height")) {
      params.set("page", page);
      params.set("welcome_text", welcome.value);
      params.set("cover_focus", focus.value);
      if (coverUrl || remove?.checked) {
        params.set("cover", coverUrl ? "new" : "none");
      }
    }
    let url = frame.dataset.previewUrl + "?" + params;
    if (url.length > 8000) {
      params.delete("welcome_text"); // Ruling 49: the preview then shows the saved text
      url = frame.dataset.previewUrl + "?" + params;
    }
    return url;
  }

  reloadPreviews = function () {
    clearTimeout(timer);
    for (const frame of frames) {
      frame.src = previewUrl(frame);
    }
  };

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

  // Up to five main colours of a logo or cover picture, as "#rrggbb", most common first.
  // Photos (strict) keep only lightness 0.2-0.8: pale skies and dark shadows make poor club colours.
  function mainColours(img, strict) {
    const [dark, light] = strict ? [0.4, 1.6] : [0.24, 1.84];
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
      if (alpha < 200 || light2 < dark || light2 > light || hi - lo < 0.25 * (1 - Math.abs(light2 - 1))) {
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
  const rows = [null, null]; // swatch rows: logo first, cover second
  const tokens = [0, 0]; // per row, so a slow decode never overwrites a newer choice

  // One builder for both rows. The cover row follows the logo row, or the picker while there is none.
  function showSwatches(slot, colours, label) {
    rows[slot]?.remove();
    rows[slot] = null;
    if (colours.length) {
      const row = (rows[slot] = document.createElement("div"));
      row.className = "appearance-logo-colours";
      row.append(label);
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
      (slot ? rows[0] || picker : picker).after(row);
    }
  }

  // Swatches from a picture's URL; revoke is true for an object URL made only for this.
  function picked(slot, url, label, revoke) {
    const mine = ++tokens[slot];
    const img = new Image();
    img.src = url || "";
    img.decode()
      .then(() => mine === tokens[slot] && showSwatches(slot, mainColours(img, slot === 1), label))
      .catch(() => mine === tokens[slot] && showSwatches(slot, [], label))
      .finally(() => revoke && URL.revokeObjectURL(url));
  }

  function logoChosen() {
    const file = upload.files[0];
    picked(0, file ? URL.createObjectURL(file) : script.dataset.logoUrl, script.dataset.swatchesLabel, file);
  }

  // The cover row reuses the preview's object URL, which lives until the file changes.
  // With the remove tick and no new file there is no cover, so no row.
  function coverChosen() {
    picked(1, coverUrl || (!remove?.checked && script.dataset.coverUrl), script.dataset.coverSwatchesLabel, false);
  }

  upload.onchange = logoChosen;
  logoChosen();
  coverChosen();
  // A remove tick restored after a failed save: the first previews still show the cover.
  if (remove?.checked) {
    reloadPreviews();
  }

  // A chosen cover file shows in the previews from an object URL, revoked when the file changes.
  coverUpload?.addEventListener("change", function () {
    coverUrl && URL.revokeObjectURL(coverUrl);
    coverUrl = coverUpload.files[0] ? URL.createObjectURL(coverUpload.files[0]) : null;
    reloadPreviews();
    coverChosen();
  });
  for (const frame of frames) {
    frame.addEventListener("load", function () {
      const img = frame.hasAttribute("data-fit-height") ? null : frame.contentDocument?.querySelector(".cover img");
      if (img && coverUrl) {
        img.src = coverUrl;
      }
    });
  }
  for (const field of [focus, remove]) {
    field?.addEventListener("change", reloadPreviews);
  }
  remove?.addEventListener("change", coverChosen);
  for (const field of [clubName, welcome]) {
    field.addEventListener("input", reloadSoon);
  }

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

  for (const name of looks) {
    fields[name].addEventListener("input", reloadSoon);
    fields[name].addEventListener("change", reloadSoon);
  }
  // The note above the previews follows the choice at once, and a value the
  // browser restored on reload.
  const note = document.querySelector(".appearance-dark-note p");
  const syncNote = function () {
    if (note) {
      note.hidden = fields.dark_mode.value !== "off";
    }
  };
  fields.dark_mode.addEventListener("change", syncNote);
  syncNote();

  const presets = document.getElementById("appearance-presets");
  if (presets) {
    for (const button of presets.querySelectorAll("button[data-accent]")) {
      button.addEventListener("click", function () {
        for (const name of looks) {
          const value = button.dataset[name];
          if (value === undefined) {
            continue;
          }
          if (name === "accent") {
            if (sixDigits.test(value)) {
              fields.accent.value = value;
            }
          } else if ([...fields[name].options].some((option) => option.value === value)) {
            fields[name].value = value;
          }
        }
        syncPicker();
        syncNote();
        reloadPreviews();
      });
    }
    presets.hidden = false;
  }
})();
