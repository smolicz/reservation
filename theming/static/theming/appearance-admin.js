"use strict";
// Appearance page extras; the form works without them.
(function () {
  // Second-colour suggestions in OKLCH (OKLab in polar form).
  function oklch(hex) {
    const [r, g, b] = [1, 3, 5].map((i) => {
      const c = parseInt(hex.slice(i, i + 2), 16) / 255;
      return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
    });
    const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
    const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
    const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
    const a = 1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s;
    const z = 0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s;
    return [0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s, Math.hypot(a, z), ((Math.atan2(z, a) * 180) / Math.PI + 360) % 360];
  }

  // Linear sRGB of an OKLCH colour: a channel outside 0-1 means it is out of gamut.
  function linear(L, C, h) {
    const [a, z] = [Math.cos, Math.sin].map((f) => C * f((h * Math.PI) / 180));
    const l = (L + 0.3963377774 * a + 0.2158037573 * z) ** 3;
    const m = (L - 0.1055613458 * a - 0.0638541728 * z) ** 3;
    const s = (L - 0.0894841775 * a - 1.291485548 * z) ** 3;
    return [4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s, -0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s];
  }

  // "#rrggbb", the chroma lowered at the same lightness and hue until the colour is in sRGB.
  function fromOklch(L, C, h) {
    let rgb = linear(L, C, h);
    while (C > 0 && rgb.some((c) => c < -1e-4 || c > 1.0001)) {
      C = Math.max(0, C - 0.002);
      rgb = linear(L, C, h);
    }
    return "#" + rgb.map((c) => {
      c = Math.min(1, Math.max(0, c));
      return Math.round(255 * (c <= 0.0031308 ? 12.92 * c : 1.055 * c ** (1 / 2.4) - 0.055)).toString(16).padStart(2, "0");
    }).join("");
  }

  const apart = (a, b) => 180 - Math.abs((Math.abs(a - b) % 360) - 180); // degrees round the circle

  // Up to three non-grey picture colours 30 degrees of hue from the club colour, then the
  // complement and split complement (a grey: orange, green, blue), 20 degrees apart.
  // Lightness 0.45-0.8, chroma at least 0.1; never the club colour (Ruling 345).
  function suggestions(club, found) {
    const [L, C, h] = oklch(club);
    const own = [...new Set(found)].filter((colour) => {
      const [, c, hue] = oklch(colour);
      return c >= 0.04 && (C < 0.04 || apart(hue, h) >= 30);
    }).slice(0, 3);
    const made = (C < 0.04 ? [50, 150, 250] : [180, 150, 210].map((turn) => (h + turn) % 360))
      .filter((hue) => own.every((colour) => apart(hue, oklch(colour)[2]) >= 20))
      .map((hue) => fromOklch(Math.min(Math.max(L, 0.45), 0.8), C < 0.04 ? 0.12 : Math.max(C, 0.1), hue));
    return [...new Set([...own, ...made])].filter((colour) => colour !== club.toLowerCase());
  }

  if (typeof module === "object") module.exports = { oklch, suggestions };
  if (typeof document === "undefined") return;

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
  // Ready-made styles set the heading font too and carry none of the other nine.
  const looks = [...names, "heading_font", "heading_style", "card_style", "buttons", "motion", "pattern", "edge", "layout", "text_size", "dark_mode"];
  const fields = Object.fromEntries(looks.map((name) => [name, form.elements.namedItem(name)]));
  const second = form.elements.namedItem("second_colour"); // apart: blank means none
  if (looks.some((name) => !fields[name]) || !second || !form.elements.logo_upload) {
    return;
  }
  const sixDigits = /^#[0-9a-f]{6}$/i;
  const { club_name: clubName, welcome_text: welcome, notice_text: notice, cover_focus: focus, remove_cover: remove, cover_upload: coverUpload, logo_alone: alone } = form.elements;
  const month = form.elements.month_overview; // not a look (Ruling 900)
  const covers = ["cover_style", "cover_tint", "welcome_style", "session_tint"].map((name) => form.elements[name]).filter(Boolean); // not looks (Rulings 1402, 1802, 2702)
  let timer = null;
  const removeLogo = form.elements.remove_logo;
  let coverUrl = null; // object URL of the chosen cover file; it never leaves the browser
  let logoUrl = null; // the same for the logo (Ruling 3022)

  function previewUrl(frame) {
    const params = new URLSearchParams(looks.map((name) => [name, fields[name].value]));
    params.set("second_colour", second.value);
    params.set("mode", frame.dataset.previewMode);
    params.set("club_name", clubName.value);
    // A chosen logo wins over the remove tick, as on save.
    if (logoUrl || removeLogo?.checked) {
      params.set("logo", logoUrl ? "new" : "none");
    }
    // The email preview (fit-height) takes only the look, the name and the logo.
    if (!frame.hasAttribute("data-fit-height")) {
      params.set("page", page);
      params.set("welcome_text", welcome.value);
      params.set("notice_text", notice.value);
      params.set("cover_focus", focus.value);
      for (const field of covers) {
        params.set(field.name, field.value);
      }
      params.set("logo_alone", alone.checked ? "1" : "0");
      params.set("month_overview", month.checked ? "1" : "0");
      if (coverUrl || remove?.checked) {
        params.set("cover", coverUrl ? "new" : "none");
      }
    }
    let url = frame.dataset.previewUrl + "?" + params;
    if (url.length > 8000) {
      params.delete("welcome_text"); // Ruling 49: the preview then shows the saved text
      params.delete("notice_text");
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
  const none = form.querySelector(".appearance-second-none"); // right after the second colour's text box
  const rows = [null, null, null]; // swatch rows: logo, cover, second colour
  const found = [[], []]; // the logo's and the cover's main colours
  let suggested = "";
  // A picker after each colour's text box; the second's shows the club colour while there is none.
  const [picker, secondPicker] = [accent, second].map(function (field, slot) {
    const input = document.createElement("input");
    input.type = "color";
    input.className = "appearance-picker";
    input.setAttribute("aria-label", script.dataset[slot ? "secondPickerLabel" : "pickerLabel"]);
    field.after(input);
    input.addEventListener("input", function () {
      field.value = input.value;
      syncPicker();
      reloadSoon();
    });
    field.addEventListener("input", syncPicker);
    return input;
  });

  // The pickers follow the text boxes, and the second colour's suggestions the club colour.
  function syncPicker() {
    const value = accent.value.trim();
    if (sixDigits.test(value)) {
      picker.value = value.toLowerCase();
      const colours = suggestions(value, found.flat());
      if (colours.join() !== suggested) { // rebuilt only when they change, so a swatch keeps the focus
        suggested = colours.join();
        showSwatches(2, colours, script.dataset.secondSwatchesLabel);
      }
    }
    const own = second.value.trim();
    secondPicker.value = sixDigits.test(own) ? own.toLowerCase() : picker.value;
  }

  syncPicker();
  second.addEventListener("input", reloadSoon);
  none.hidden = false;
  none.addEventListener("click", function () {
    second.value = "";
    syncPicker();
    reloadPreviews();
  });

  // Up to five main colours of a logo or cover picture, as "#rrggbb", most common first.
  // Photos (strict) keep only lightness 0.2-0.8: skies and shadows make poor club colours.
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
      // Drop small shares (soft edges) and near-repeats: same lightness band, hue one step away.
      if (bucket[1] >= counted / 20 && !kept.some(([key]) => key % 3 === bucket[0] % 3 && (Math.abs(key - bucket[0]) + 3) % 72 <= 6)) {
        kept.push(bucket);
      }
    }
    return kept.slice(0, 5).map(([, n, ...rgb]) => "#" + rgb.map((v) => Math.round(v / n).toString(16).padStart(2, "0")).join(""));
  }

  const upload = form.elements.logo_upload;
  const tokens = [0, 0]; // per picture row, so a slow decode never overwrites a newer choice

  // One builder for every row. The cover row follows the logo row, or the picker while there is
  // none; the second colour's suggestions follow its "No second colour" button.
  function showSwatches(slot, colours, label) {
    rows[slot]?.remove();
    rows[slot] = null;
    if (colours.length) {
      const field = slot > 1 ? second : accent;
      const row = (rows[slot] = document.createElement("div"));
      row.className = "appearance-logo-colours";
      row.append(label);
      for (const colour of colours) {
        const swatch = row.appendChild(document.createElement("button"));
        swatch.type = "button";
        swatch.style.background = colour;
        swatch.setAttribute("aria-label", script.dataset[slot > 1 ? "secondSwatchLabel" : "swatchLabel"].replace("%s", colour));
        swatch.onclick = () => {
          field.value = colour;
          syncPicker();
          reloadPreviews();
        };
      }
      (slot > 1 ? none : slot ? rows[0] || picker : picker).after(row);
    }
  }

  // Swatches from a picture's URL; the second colour's suggestions start with its colours.
  function picked(slot, url, label) {
    const mine = ++tokens[slot];
    const img = new Image();
    img.src = url || "";
    const show = (colours) => {
      if (mine === tokens[slot]) {
        found[slot] = colours;
        showSwatches(slot, colours, label);
        syncPicker();
      }
    };
    img.decode()
      .then(() => show(mainColours(img, slot === 1)))
      .catch(() => show([]));
  }

  // A remove tick and no new file: no picture, so no row.
  function logoChosen() {
    picked(0, logoUrl || (!removeLogo?.checked && script.dataset.logoUrl), script.dataset.swatchesLabel);
  }

  function coverChosen() {
    picked(1, coverUrl || (!remove?.checked && script.dataset.coverUrl), script.dataset.coverSwatchesLabel);
  }

  // One object URL per chosen file, for the previews and the swatches, revoked on change.
  const fresh = (input, old) => {
    old && URL.revokeObjectURL(old);
    return input.files[0] ? URL.createObjectURL(input.files[0]) : null;
  };
  upload.onchange = function () {
    logoUrl = fresh(upload, logoUrl);
    reloadPreviews();
    logoChosen();
  };
  logoChosen();
  coverChosen();
  // A remove tick restored after a failed save: the first previews still show the picture.
  if (remove?.checked || removeLogo?.checked) {
    reloadPreviews();
  }

  coverUpload?.addEventListener("change", function () {
    coverUrl = fresh(coverUpload, coverUrl);
    reloadPreviews();
    coverChosen();
  });
  // The chosen files go where a preview asking for them drew them (Ruling 3050b).
  for (const frame of frames) {
    frame.addEventListener("load", function () {
      const doc = frame.contentDocument;
      const put = (url, ask, places) => url && doc?.location.search.includes(ask) && doc.querySelectorAll(places).forEach((img) => (img.src = url));
      put(coverUrl, "cover=new", ".cover img");
      put(logoUrl, "logo=new", frame.hasAttribute("data-fit-height") ? "img" : "[data-pick=logo],.welcome>img");
    });
  }
  for (const field of [focus, remove, alone]) {
    field?.addEventListener("change", reloadPreviews);
  }
  removeLogo?.addEventListener("change", reloadPreviews);
  month.addEventListener("change", reloadPreviews);
  for (const field of covers) {
    field.addEventListener("change", reloadPreviews);
  }
  remove?.addEventListener("change", coverChosen);
  removeLogo?.addEventListener("change", logoChosen);
  for (const field of [clubName, welcome, notice]) {
    field.addEventListener("input", reloadSoon);
  }

  function fit(frame) {
    try {
      frame.style.blockSize = Math.ceil(frame.contentDocument.documentElement.getBoundingClientRect().height) + "px";
    } catch {}
  }

  // And when its width changes (Ruling 2652): from a load on, in the next frame.
  for (const frame of document.querySelectorAll("iframe[data-fit-height]")) {
    const resized = new ResizeObserver(() => requestAnimationFrame(() => fit(frame)));
    frame.onload = () => {
      fit(frame);
      resized.observe(frame);
    };
    addEventListener("load", frame.onload);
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
        // A button carries an empty second colour (none) or its own.
        const own = button.dataset.second_colour;
        if (own === "" || sixDigits.test(own)) {
          second.value = own;
        }
        syncPicker();
        syncNote();
        reloadPreviews();
      });
    }
    presets.hidden = false;
  }

  // After Back, Chromium puts the last values back without an event, a chosen file too;
  // each field unlike the page as sent tells the rest, as by hand (Rulings 1343, 3052a).
  addEventListener("pageshow", function () {
    for (const own of form.elements) {
      if (!own.name) {
        continue;
      }
      const box = own.type === "checkbox" || own.type === "radio";
      const options = [...(own.options || [])];
      const first = Math.max(0, options.findIndex((o) => o.defaultSelected));
      const moved = own.multiple ? options.some((o) => o.selected !== o.defaultSelected)
        : own.options ? own.selectedIndex !== first
        : box ? own.checked !== own.defaultChecked : own.value !== own.defaultValue;
      if (moved) {
        own.dispatchEvent(new Event(own.options || box || own.files ? "change" : "input", { bubbles: true }));
      }
    }
  });
})();
