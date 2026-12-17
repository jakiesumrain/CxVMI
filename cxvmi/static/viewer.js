"use strict";

const form = document.querySelector("#parameters");
const status = document.querySelector("#status");
const runButton = document.querySelector("#run");
const canvas = document.querySelector("#plot");
const ctx = canvas.getContext("2d");
const projection = document.querySelector("#projection");
const equalScaleButton = document.querySelector("#equal-scale");
const cards = document.querySelector("#cards");
const legend = document.querySelector("#legend");
const outcomes = document.querySelector("#outcomes");
const recorded = document.querySelector("#recorded-run");
const loadButton = document.querySelector("#load");
const saveButton = document.querySelector("#export");
const runFile = document.querySelector("#run-file");
const folderControls = document.querySelector("#results-folder");
const folderName = document.querySelector("#results-folder-name");
const chooseFolderButton = document.querySelector("#choose-results-folder");
const clearFolderButton = document.querySelector("#clear-results-folder");
const fileStatus = document.querySelector("#file-status");
const resetButton = document.querySelector("#defaults");
const inputs = Array.from(form.querySelectorAll("input[name], select[name]"));
const inputStorageKey = "cxvmi.viewer.inputs.v1";
const folderPickerId = "cxvmi-results";

const names = {mirror: "Vertical mirror", mesh: "Mesh and hollow"};
const configChoices = {scatter_law: ["specular", "diffuse"], mesh_layout: ["square", "parallel"]};
const series = {
  stray: ["Stray", "#007761"],
  entered_hollow: ["Entered hollow", "#2f71a7"],
  absorbed: ["Absorbed", "#a05130"],
  outside_footprint: ["Outside footprint", "#83969d"],
  no_downstream_crossing: ["No downstream crossing", "#7253a2"],
  collision_limit: ["Unresolved", "#bd4a44"],
};
let defaults, results, resultsFolder, view, drag;
let worker, busy = false;
let equalSideScale = true;
let activeGeometry = "mirror";
let activeSource = "primary";
const visible = new Set(Object.keys(series));

const number = new Intl.NumberFormat("en");
const intervalPercent = new Intl.NumberFormat("en", {style: "percent", maximumSignificantDigits: 3});
function percentage(value, digits = 2) {
  if (value === null || value === undefined) return "—";
  if (value > 0 && value < .0001) return "<0.01%";
  return (100 * value).toFixed(digits) + "%";
}
function setStatus(message, error = false) {
  status.textContent = message;
  status.classList.toggle("error", error);
}
function setFileStatus(message, error = false) {
  fileStatus.textContent = message;
  fileStatus.classList.toggle("error", error);
  fileStatus.hidden = !message;
}
function completeConfig(config) {
  return {
    secondary_energy_ev: config.energy_ev,
    cylinder_wall_mm: 0,
    mesh_layout: "parallel",
    ...config,
  };
}
function applySettings(settings) {
  for (const [key, value] of Object.entries(completeConfig(settings.config))) {
    if (form.elements[key]) form.elements[key].value = value;
  }
  form.elements.scatter_percent.value = settings.config.scatter_probability * 100;
  for (const key of ["primaries", "secondaries", "seed", "geometry"]) {
    form.elements[key].value = settings[key] ?? "both";
  }
}

function rememberInputs() {
  const values = Object.fromEntries(inputs.map((input) => [input.name, input.value]));
  try {
    localStorage.setItem(inputStorageKey, JSON.stringify(values));
  } catch {
    // The viewer also runs when browser storage is unavailable.
  }
}

function restoreInputs() {
  let values;
  try {
    values = JSON.parse(localStorage.getItem(inputStorageKey));
  } catch {
    return false;
  }
  if (!values || typeof values !== "object") return false;
  for (const input of inputs) {
    const value = values[input.name];
    if (typeof value !== "string") continue;
    if (input.options && !Array.from(input.options).some((option) => option.value === value)) continue;
    input.value = value;
  }
  return true;
}

function settingsFromRun(value) {
  const invalid = () => { throw new Error("Choose a saved CxVMI run with settings and results."); };
  const object = (v) => v && typeof v === "object" && !Array.isArray(v);
  if (!object(value?.results) || !object(value.config) || !Number.isSafeInteger(value.seed)) invalid();
  const config = completeConfig(value.config);
  const entries = Object.entries(value.results);
  if (!entries.length || entries.some(([id]) => !Object.hasOwn(names, id))) invalid();
  for (const [key, example] of Object.entries(defaults.config)) {
    const field = config[key];
    if (typeof example === "number" ? !Number.isFinite(field) : !configChoices[key].includes(field)) invalid();
  }
  for (const [, result] of entries) {
    if (!object(result) || !["upstream_mm", "scoring_plane_mm", "wire_radius_mm"]
      .every((key) => Number.isFinite(result[key])) || !Array.isArray(result.wires)) invalid();
    if (result.wires.some((wire) => !Array.isArray(wire) || wire.length !== 2 || !wire.every(Number.isFinite))) invalid();
    for (const source of ["primary", "secondary"]) {
      const pop = result[source];
      if (!object(pop) || !object(pop.outcomes) || !object(pop.paths) ||
        ![pop.launched, pop.requested].every((n) => Number.isSafeInteger(n) && n >= 0)) invalid();
      if (Object.entries(pop.outcomes).some(([key, count]) => !Object.hasOwn(series, key) ||
        !Number.isSafeInteger(count) || count < 0)) invalid();
      for (const stat of [pop.escape_per_eligible, pop.escape_per_launch]) {
        if (!object(stat) || !Number.isSafeInteger(stat.numerator) || !Number.isSafeInteger(stat.denominator) ||
          (stat.fraction !== null && !Number.isFinite(stat.fraction)) ||
          (stat.ci95 !== null && (!Array.isArray(stat.ci95) || stat.ci95.length !== 2 || !stat.ci95.every(Number.isFinite)))) invalid();
        if (stat.unresolved !== undefined && (!Number.isSafeInteger(stat.unresolved) ||
          stat.unresolved < 0 || stat.numerator + stat.unresolved > stat.denominator)) invalid();
      }
      for (const [key, paths] of Object.entries(pop.paths)) {
        if (!Object.hasOwn(series, key) || !Array.isArray(paths) || paths.some((path) =>
          !Array.isArray(path) || path.some((point) =>
            !Array.isArray(point) || point.length !== 3 || !point.every(Number.isFinite)))) invalid();
      }
    }
  }
  const [id, result] = entries[0];
  return {
    config,
    seed: value.seed,
    geometry: entries.length === 2 ? "both" : id,
    primaries: result.primary.requested,
    secondaries: result.secondary.requested,
  };
}

function showRun(value) {
  results = {...value, config: completeConfig(value.config)};
  visible.clear();
  Object.keys(series).forEach((key) => visible.add(key));
  updateView();
}
function restoreRun(value) {
  const settings = settingsFromRun(value);
  applySettings(settings);
  showRun(value);
}

function folderPreference(mode, operation) {
  return new Promise((resolve, reject) => {
    const open = window.indexedDB.open("cxvmi.viewer", 1);
    open.onupgradeneeded = () => open.result.createObjectStore("preferences");
    open.onerror = () => reject(open.error);
    open.onsuccess = () => {
      const db = open.result;
      try {
        const transaction = db.transaction("preferences", mode);
        const request = operation(transaction.objectStore("preferences"));
        transaction.oncomplete = () => {
          db.close();
          resolve(request.result);
        };
        transaction.onabort = () => {
          db.close();
          reject(transaction.error);
        };
      } catch (error) {
        db.close();
        reject(error);
      }
    };
  });
}

function setResultsFolder(folder) {
  resultsFolder = folder;
  folderName.value = folder?.name ?? "";
  clearFolderButton.hidden = !folder;
}

async function restoreResultsFolder() {
  if (typeof window.showDirectoryPicker !== "function" || typeof window.showOpenFilePicker !== "function") return;
  try {
    const saved = await folderPreference("readonly", (store) => store.get("resultsFolder"));
    if (saved?.kind === "directory") setResultsFolder(saved);
  } catch {
    // The folder picker works for the current tab even without IndexedDB.
  } finally {
    folderControls.hidden = false;
  }
}

async function chooseResultsFolder() {
  if (busy) return;
  setBusy(true);
  try {
    const options = {id: folderPickerId, mode: "readwrite"};
    if (resultsFolder) options.startIn = resultsFolder;
    const folder = await window.showDirectoryPicker(options);
    setResultsFolder(folder);
    try {
      await folderPreference("readwrite", (store) => store.put(folder, "resultsFolder"));
      setFileStatus("Results folder set to " + folder.name + ".");
    } catch {
      setFileStatus("Results folder set for this tab. Browser storage is unavailable.");
    }
  } catch (error) {
    if (error.name !== "AbortError") setFileStatus("Could not choose a folder. " + error.message, true);
  } finally {
    setBusy(false);
  }
}

async function clearResultsFolder() {
  if (busy) return;
  setBusy(true);
  setResultsFolder(undefined);
  try {
    await folderPreference("readwrite", (store) => store.delete("resultsFolder"));
    setFileStatus("Results folder cleared.");
  } catch {
    setFileStatus("Results folder cleared for this tab. The browser could not update the saved folder.", true);
  } finally {
    setBusy(false);
  }
}

function downloadRun(run) {
  const url = URL.createObjectURL(new Blob([JSON.stringify(run)], {type: "application/json"}));
  const link = document.createElement("a");
  link.href = url;
  link.download = "cxvmi-run-" + run.seed + ".json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 500);
}

async function saveRun() {
  if (busy || !results) return;
  const run = results;
  const folder = resultsFolder;
  if (!folder) {
    downloadRun(run);
    return;
  }
  setBusy(true);
  try {
    if (await folder.requestPermission({mode: "readwrite"}) !== "granted") {
      throw new Error("Allow write access to the results folder or choose another folder.");
    }
    const time = new Date().toISOString().replace(/[:.]/g, "-");
    const filename = `cxvmi-run-${run.seed}-${time}-${crypto.randomUUID().slice(0, 8)}.json`;
    const file = await folder.getFileHandle(filename, {create: true});
    const writer = await file.createWritable();
    try {
      await writer.write(JSON.stringify(run));
      await writer.close();
    } catch (error) {
      await writer.abort().catch(() => {});
      throw error;
    }
    setFileStatus("Saved " + filename + " in " + folder.name + ".");
  } catch (error) {
    setFileStatus("Could not save the run. " + error.message, true);
  } finally {
    setBusy(false);
  }
}

async function importRun(file) {
  const value = JSON.parse(await file.text());
  restoreRun(value);
  rememberInputs();
  setFileStatus("Loaded " + file.name + " · seed " + value.seed);
}

function showLoadError(error) {
  if (error.name === "AbortError") return;
  setFileStatus(error instanceof SyntaxError ? "This file does not contain a valid saved run."
    : "Could not load the run. " + error.message, true);
}

async function loadRun() {
  if (busy) return;
  if (!resultsFolder) {
    runFile.click();
    return;
  }
  setBusy(true);
  try {
    const [handle] = await window.showOpenFilePicker({
      id: folderPickerId, startIn: resultsFolder,
      types: [{description: "CxVMI run", accept: {"application/json": [".json"]}}],
    });
    await importRun(await handle.getFile());
  } catch (error) {
    showLoadError(error);
  } finally {
    setBusy(false);
  }
}
function currentData() {
  return results?.results[activeGeometry];
}
function currentPopulation() {
  return currentData()?.[activeSource];
}
function activeProportion(population) {
  return activeSource === "primary" ? population.escape_per_eligible : population.escape_per_launch;
}

function renderCards() {
  cards.replaceChildren();
  for (const [id, data] of Object.entries(results.results)) {
    const population = data[activeSource];
    const proportion = activeProportion(population);
    const button = document.createElement("button");
    button.className = "metric";
    button.type = "button";
    button.setAttribute("aria-pressed", id === activeGeometry);
    const title = document.createElement("span");
    title.className = "metric-label";
    title.textContent = names[id];
    const value = document.createElement("span");
    value.className = "metric-value";
    value.textContent = proportion.fraction === 0 ? "0 observed" : percentage(proportion.fraction);
    const detail = document.createElement("span");
    detail.className = "metric-detail";
    detail.textContent = proportion.ci95
      ? number.format(proportion.numerator) + " / " + number.format(proportion.denominator)
        + " · 95% CI " + proportion.ci95.map((p) => intervalPercent.format(p)).join("–")
      : "No eligible trajectories";
    if (proportion.denominator && proportion.unresolved) {
      const {numerator, denominator, unresolved} = proportion;
      const limits = [numerator / denominator, (numerator + unresolved) / denominator];
      value.textContent = limits.map((p) => intervalPercent.format(p)).join("–");
      detail.textContent = "Sample bounds · " + number.format(numerator) + " escaped, "
        + number.format(unresolved) + " unresolved out of " + number.format(denominator);
    } else if (proportion.unresolved === undefined && population.outcomes.collision_limit) {
      value.textContent = "Incomplete";
      detail.textContent = "This older run reached the collision limit. Rerun to see bounds.";
    }
    button.append(title, value, detail);
    button.addEventListener("click", () => {
      activeGeometry = id;
      updateView();
    });
    cards.append(button);
  }
}

function renderOutcomes() {
  const pop = currentPopulation();
  outcomes.replaceChildren();
  for (const [key, count] of Object.entries(pop.outcomes)) {
    if (!count && ["entered_hollow", "no_downstream_crossing", "collision_limit"].includes(key)) continue;
    const row = document.createElement("div");
    row.className = "outcome";
    const [name, color] = series[key];
    row.style.setProperty("--series", color);
    const title = document.createElement("span");
    title.className = "outcome-name";
    const swatch = document.createElement("i");
    swatch.className = "swatch";
    title.append(swatch, name);
    const track = document.createElement("div");
    track.className = "track";
    const fill = document.createElement("div");
    fill.className = "fill";
    const portion = pop.launched ? count / pop.launched : 0;
    fill.style.width = (portion * 100) + "%";
    track.append(fill);
    const total = document.createElement("span");
    total.className = "count";
    total.textContent = number.format(count);
    const share = document.createElement("span");
    share.className = "share";
    share.textContent = percentage(portion, 1);
    row.append(title, track, total, share);
    outcomes.append(row);
  }
}

function renderLegend() {
  legend.replaceChildren();
  for (const key of Object.keys(series)) {
    if (!currentPopulation().paths[key]) continue;
    const [name, color] = series[key];
    const button = document.createElement("button");
    button.type = "button";
    button.setAttribute("aria-pressed", visible.has(key));
    button.style.setProperty("--series", color);
    const swatch = document.createElement("i");
    swatch.className = "swatch";
    button.append(swatch, name);
    button.addEventListener("click", () => {
      if (visible.has(key)) visible.delete(key);
      else visible.add(key);
      button.setAttribute("aria-pressed", visible.has(key));
      drawPlot();
    });
    legend.append(button);
  }
}

function ordinate(p) {
  if (projection.value === "radial") return Math.hypot(p[1], p[2]);
  return projection.value === "y" ? p[1] : p[2];
}

function abscissa(p) {
  return projection.value === "front" ? p[1] : p[0];
}

function isSideView() {
  return projection.value === "y" || projection.value === "z";
}

function fitPlot() {
  const data = currentData();
  if (!data) return;
  const radius = results.config.radius_mm;
  const outerRadius = radius + (activeGeometry === "mesh" ? results.config.cylinder_wall_mm : 0);
  const front = projection.value === "front";
  const sourcePaths = Object.values(currentPopulation().paths).flat();
  const focusOnPaths = activeSource === "secondary" && !front && sourcePaths.some((path) => path.length > 1);
  let maxY = focusOnPaths ? 0 : outerRadius * 1.3;
  let minX = focusOnPaths ? data.upstream_mm : Math.min(0, data.upstream_mm);
  for (const path of sourcePaths) {
    for (const point of path) {
      minX = Math.min(minX, point[0]);
      const extent = front ? Math.hypot(point[1], point[2]) : Math.abs(ordinate(point));
      maxY = Math.max(maxY, focusOnPaths ? extent : Math.min(outerRadius * 3, extent));
    }
  }
  if (focusOnPaths) maxY = Math.max(.01, maxY * 1.1);
  const xSpan = Math.max(.01, data.scoring_plane_mm - minX);
  view = front ? {x0: -maxY, x1: maxY, y0: -maxY, y1: maxY} : {
    x0: minX - .08 * xSpan, x1: data.scoring_plane_mm + .10 * xSpan,
    y0: projection.value === "radial" ? -.08 * maxY : -maxY, y1: maxY,
  };
  drawPlot();
}

function plotSize() {
  const {width: w, height: h} = canvas.getBoundingClientRect();
  const size = {w, h, left: 56, right: 16, top: 12, bottom: 37};
  if (projection.value === "front") {
    // Keep the two transverse axes at the same scale when the canvas resizes.
    const extra = w - size.left - size.right - (h - size.top - size.bottom);
    size.left += Math.max(0, extra / 2);
    size.right += Math.max(0, extra / 2);
    size.top += Math.max(0, -extra / 2);
    size.bottom += Math.max(0, -extra / 2);
  }
  return size;
}
function plotView(size) {
  if (!equalSideScale || !isSideView()) return view;
  const width = size.w - size.left - size.right;
  const height = size.h - size.top - size.bottom;
  if (width <= 0 || height <= 0) return view;
  const xSpan = view.x1 - view.x0;
  const ySpan = view.y1 - view.y0;
  const mmPerPixel = Math.max(xSpan / width, ySpan / height);
  const xPadding = (mmPerPixel * width - xSpan) / 2;
  const yPadding = (mmPerPixel * height - ySpan) / 2;
  return {
    x0: view.x0 - xPadding, x1: view.x1 + xPadding,
    y0: view.y0 - yPadding, y1: view.y1 + yPadding,
  };
}
function toPixels(size, bounds) {
  return {
    px: (x) => size.left + (x - bounds.x0) / (bounds.x1 - bounds.x0) * (size.w - size.left - size.right),
    py: (y) => size.h - size.bottom - (y - bounds.y0) / (bounds.y1 - bounds.y0) * (size.h - size.top - size.bottom),
  };
}
function formatTick(value, step) {
  if (value === 0) return "0";
  return new Intl.NumberFormat("en", {maximumFractionDigits: Math.min(8, Math.max(0, -Math.floor(Math.log10(step))))}).format(value);
}
function gridSteps(low, high, maxTicks) {
  const rough = (high - low) / maxTicks;
  const base = 10 ** Math.floor(Math.log10(rough));
  const step = [1, 2, 5, 10].map((n) => n * base).find((n) => n >= rough);
  const ticks = [];
  for (let tick = Math.ceil(low / step); tick * step <= high; tick += 1) ticks.push(tick * step);
  return [ticks, step];
}

function drawFrontStop(data, px, py, radius) {
  const mirror = activeGeometry === "mirror";
  const outer = radius + (mirror ? 0 : results.config.cylinder_wall_mm);
  const circle = (r) => {
    ctx.moveTo(px(r), py(0));
    ctx.arc(px(0), py(0), px(r) - px(0), 0, 2 * Math.PI);
  };
  ctx.beginPath();
  circle(outer);
  if (!mirror && outer > radius) circle(radius);
  if (mirror || outer > radius) {
    ctx.fillStyle = "#d3e0df";
    ctx.fill("evenodd");
  }
  ctx.stroke();
  if (mirror) return;

  const square = results.config.mesh_layout === "square";
  ctx.lineWidth = Math.max(.75, px(2 * data.wire_radius_mm) - px(0));
  ctx.beginPath();
  for (const [center, half] of data.wires) {
    ctx.moveTo(px(center), py(-half));
    ctx.lineTo(px(center), py(half));
    if (square) {
      ctx.moveTo(px(-half), py(center));
      ctx.lineTo(px(half), py(center));
    }
  }
  ctx.stroke();
}

function drawTrajectoryMarkers(markers) {
  ctx.globalAlpha = 1;
  ctx.fillStyle = "white";
  ctx.strokeStyle = "#24464b";
  ctx.lineWidth = 1.5;
  for (const {launch: [x, y]} of markers) {
    ctx.beginPath();
    ctx.arc(x, y, 5, 0, 2 * Math.PI);
    ctx.fill();
    ctx.stroke();
  }
  ctx.strokeStyle = "white";
  ctx.lineWidth = 1;
  for (const {end: [x, y], color} of markers) {
    ctx.fillStyle = color;
    ctx.fillRect(x - 3, y - 3, 6, 6);
    ctx.strokeRect(x - 3, y - 3, 6, 6);
  }
}

function drawPlot() {
  const data = currentData();
  if (!data || !view) return;
  const size = plotSize();
  const {w, h, left, right, top, bottom} = size;
  if (w < 100 || h < 100) return;
  const pixelRatio = window.devicePixelRatio || 1;
  canvas.width = Math.round(w * pixelRatio);
  canvas.height = Math.round(h * pixelRatio);
  ctx.setTransform(pixelRatio, 0, 0, pixelRatio, 0, 0);
  const bounds = plotView(size);
  const {px, py} = toPixels(size, bounds);
  const radius = results.config.radius_mm;
  const radial = projection.value === "radial";
  const front = projection.value === "front";
  const [xs, dx] = gridSteps(bounds.x0, bounds.x1, Math.max(3, Math.round((w - left - right) / 96)));
  const [ys, dy] = gridSteps(bounds.y0, bounds.y1, 7);
  ctx.strokeStyle = "#e4edeb";
  ctx.fillStyle = "#456363";
  ctx.font = "11px Segoe UI, sans-serif";
  ctx.textAlign = "center";
  ctx.textBaseline = "top";
  ctx.beginPath();
  for (const x of xs) {
    ctx.moveTo(px(x), top);
    ctx.lineTo(px(x), h - bottom);
    ctx.fillText(formatTick(x, dx), px(x), h - bottom + 5);
  }
  ctx.textAlign = "right";
  ctx.textBaseline = "middle";
  for (const y of ys) {
    ctx.moveTo(left, py(y));
    ctx.lineTo(w - right, py(y));
    ctx.fillText(formatTick(y, dy), left - 7, py(y));
  }
  ctx.stroke();
  ctx.strokeStyle = "#c5d6d2";
  ctx.strokeRect(left, top, w - left - right, h - top - bottom);
  ctx.font = "12px Segoe UI, sans-serif";
  ctx.textAlign = "center";
  ctx.fillText(front ? "Transverse y (mm)" : "Axial position x (mm)", (w + left - right) / 2, h - bottom + 28);
  ctx.save();
  ctx.translate(left - 45, (h + top - bottom) / 2);
  ctx.rotate(-Math.PI / 2);
  ctx.fillText(radial ? "Radius r (mm)" : "Transverse " + (front ? "z" : projection.value) + " (mm)", 0, 0);
  ctx.restore();

  ctx.save();
  ctx.beginPath();
  ctx.rect(left, top, w - left - right, h - top - bottom);
  ctx.clip();
  ctx.strokeStyle = "#597477";
  ctx.fillStyle = "#597477";
  const wireSection = activeGeometry === "mesh"
    && (projection.value === "y" || (projection.value === "z" && results.config.mesh_layout === "square"));
  if (front) {
    drawFrontStop(data, px, py, radius);
  } else if (!wireSection) {
    const x = px(data.scoring_plane_mm);
    ctx.lineWidth = activeGeometry === "mirror" ? 3 : 1.2;
    if (activeGeometry === "mesh") ctx.setLineDash([4, 4]);
    ctx.beginPath();
    ctx.moveTo(x, py(radial ? 0 : -radius));
    ctx.lineTo(x, py(radius));
    ctx.stroke();
    ctx.setLineDash([]);
  } else {
    const x = (data.upstream_mm + data.scoring_plane_mm) / 2;
    const rx = Math.max(.65, Math.abs(px(data.wire_radius_mm) - px(0)));
    const ry = Math.max(.65, Math.abs(py(data.wire_radius_mm) - py(0)));
    for (const [center] of data.wires) {
      ctx.beginPath();
      ctx.ellipse(px(x), py(center), rx, ry, 0, 0, 2 * Math.PI);
      ctx.fill();
    }
  }
  if (!front && activeGeometry === "mesh" && results.config.cylinder_wall_mm > 0) {
    const outside = radius + results.config.cylinder_wall_mm;
    const x = px(data.scoring_plane_mm);
    ctx.lineWidth = 3;
    ctx.beginPath();
    for (const sign of radial ? [1] : [-1, 1]) {
      ctx.moveTo(x, py(sign * radius));
      ctx.lineTo(x, py(sign * outside));
    }
    ctx.stroke();
  }
  const paths = currentPopulation().paths;
  const markers = [];
  for (const key of Object.keys(series).reverse()) {
    if (!visible.has(key)) continue;
    const color = series[key][1];
    ctx.strokeStyle = color;
    ctx.globalAlpha = key === "stray" ? .92 : .46;
    ctx.lineWidth = key === "stray" ? 2 : 1.1;
    for (const path of paths[key] ?? []) {
      if (!path.length) continue;
      const first = path[0];
      const last = path.at(-1);
      const launch = [px(abscissa(first)), py(ordinate(first))];
      const end = [px(abscissa(last)), py(ordinate(last))];
      markers.push({launch, end, color});
      if (path.length === 1) continue;
      ctx.beginPath();
      ctx.moveTo(...launch);
      for (const point of path.slice(1)) ctx.lineTo(px(abscissa(point)), py(ordinate(point)));
      ctx.stroke();
    }
  }
  drawTrajectoryMarkers(markers);
  ctx.restore();
  document.querySelector("#plot-empty").hidden = markers.length > 0;
}

function updateView() {
  if (!results.results[activeGeometry]) activeGeometry = Object.keys(results.results)[0];
  document.querySelector("#denominator").textContent = activeSource === "primary"
    ? "Strays per eligible arrival at the mirror or mesh opening."
    : "Strays per emitted electron launched to the left.";
  const stopName = activeGeometry === "mesh" && results.config.mesh_layout === "square" ? "Square grid and hollow" : names[activeGeometry];
  document.querySelector("#chart-subtitle").textContent = stopName
    + " · " + activeSource + " electrons · up to 12 sampled paths per outcome";
  renderCards();
  renderLegend();
  renderOutcomes();
  fitPlot();
  saveButton.disabled = busy;
}

function setBusy(value) {
  busy = value;
  runButton.disabled = resetButton.disabled = loadButton.disabled = value;
  chooseFolderButton.disabled = clearFolderButton.disabled = value;
  saveButton.disabled = value || !results;
  for (const fieldset of form.querySelectorAll("fieldset")) fieldset.disabled = value;
}

function runInBrowser(request) {
  return new Promise((resolve, reject) => {
    let startup;
    if (!worker) {
      const script = JSON.parse(document.querySelector("#python-worker").textContent);
      const url = URL.createObjectURL(new Blob([script], {type: "text/javascript"}));
      try {
        worker = new Worker(url);
      } finally {
        URL.revokeObjectURL(url);
      }
      const runtime = document.querySelector("#python-runtime");
      startup = {
        source: JSON.parse(document.querySelector("#python-source").textContent),
        assets: runtime ? JSON.parse(runtime.textContent) : null,
      };
    }
    worker.onerror = (event) => {
      worker.terminate();
      worker = undefined;
      reject(new Error(event.message || "The browser could not start Python."));
    };
    worker.onmessage = ({data}) => {
      if (data.phase === "tracking") {
        setStatus("Tracking trajectories…");
      } else if (data.error) {
        worker.terminate();
        worker = undefined;
        reject(new Error(data.error));
      } else {
        resolve(data.result);
      }
    };
    worker.postMessage({request, ...startup});
  });
}

async function runOnServer(request) {
  const response = await fetch("/api/simulate", {
    method: "POST", headers: {"Content-Type": "application/json"},
    body: JSON.stringify(request),
  });
  const value = await response.json();
  if (!response.ok) throw new Error(value.error);
  return value;
}

async function run() {
  if (busy || !form.reportValidity()) return;
  const fields = new FormData(form);
  const config = {...defaults.config};
  for (const key of Object.keys(config)) {
    if (fields.has(key)) config[key] = Object.hasOwn(configChoices, key) ? fields.get(key) : Number(fields.get(key));
  }
  config.scatter_probability = Number(fields.get("scatter_percent")) / 100;
  const request = {config, geometry: fields.get("geometry"), ...Object.fromEntries(
    ["primaries", "secondaries", "seed"].map((key) => [key, Number(fields.get(key))])
  )};
  if (!Number.isSafeInteger(request.seed)) {
    setStatus("Enter a random seed between −9,007,199,254,740,991 and 9,007,199,254,740,991.", true);
    return;
  }
  setBusy(true);
  setStatus(recorded && !worker ? "Starting Python in the browser…" : "Tracking trajectories…");
  try {
    const value = await (recorded ? runInBrowser(request) : runOnServer(request));
    if (value.error) throw new Error(value.error);
    showRun(value);
    const unresolved = Object.values(results.results).reduce((sum, data) =>
      sum + data.primary.outcomes.collision_limit + data.secondary.outcomes.collision_limit, 0);
    const missing = Object.values(results.results).some((data) =>
      data.secondary.requested > 0 && data.secondary.launched === 0);
    const olderServer = !recorded && !Object.hasOwn(defaults.config, "mesh_layout");
    setStatus(olderServer ? "Restart the local server to run the current model."
      : unresolved ? number.format(unresolved) + " histories reached the collision limit."
      : missing ? "No wires intersect the selected laser spot." : "Completed · seed " + results.seed);
  } catch (error) {
    setStatus(error.message, true);
  } finally {
    setBusy(false);
  }
}

function wireControls() {
  document.querySelector("#source-tabs").addEventListener("click", (event) => {
    const source = event.target.dataset.source;
    if (!source || !results) return;
    activeSource = source;
    for (const button of event.currentTarget.querySelectorAll("button")) {
      button.setAttribute("aria-pressed", button.dataset.source === source);
    }
    updateView();
  });
  resetButton.addEventListener("click", () => {
    applySettings(defaults);
    rememberInputs();
    setStatus("Defaults restored. Run the simulation to update the plots.");
  });
  document.querySelector("#fit").addEventListener("click", fitPlot);
  canvas.addEventListener("dblclick", fitPlot);
  projection.addEventListener("change", () => {
    equalScaleButton.hidden = !isSideView();
    fitPlot();
  });
  equalScaleButton.addEventListener("click", () => {
    equalSideScale = !equalSideScale;
    equalScaleButton.setAttribute("aria-pressed", String(equalSideScale));
    fitPlot();
  });
  chooseFolderButton.addEventListener("click", chooseResultsFolder);
  clearFolderButton.addEventListener("click", clearResultsFolder);
  saveButton.addEventListener("click", saveRun);
  loadButton.addEventListener("click", loadRun);
  runFile.addEventListener("change", async () => {
    const file = runFile.files[0];
    runFile.value = "";
    if (!file || busy) return;
    setBusy(true);
    try {
      await importRun(file);
    } catch (error) {
      showLoadError(error);
    } finally {
      setBusy(false);
    }
  });
  canvas.addEventListener("wheel", (event) => {
    if (!view) return;
    event.preventDefault();
    const size = plotSize();
    const bounds = plotView(size);
    const sx = (event.offsetX - size.left) / (size.w - size.left - size.right);
    const sy = (size.h - size.bottom - event.offsetY) / (size.h - size.top - size.bottom);
    const scale = Math.exp(Math.max(-.65, Math.min(.65, event.deltaY * .0015)));
    const xSpan = bounds.x1 - bounds.x0;
    const ySpan = bounds.y1 - bounds.y0;
    const x = bounds.x0 + sx * xSpan;
    const y = bounds.y0 + sy * ySpan;
    if (scale < 1 && (xSpan < .00005 || ySpan < .00005)) return;
    if (scale > 1 && (xSpan > 1e8 || ySpan > 1e8)) return;
    view = {x0: x + (bounds.x0 - x) * scale, x1: x + (bounds.x1 - x) * scale,
            y0: y + (bounds.y0 - y) * scale, y1: y + (bounds.y1 - y) * scale};
    drawPlot();
  }, {passive: false});
  canvas.addEventListener("pointerdown", (event) => {
    if (!view) return;
    canvas.setPointerCapture(event.pointerId);
    drag = [event.clientX, event.clientY, event.pointerId];
  });
  canvas.addEventListener("pointermove", (event) => {
    if (!drag || drag[2] !== event.pointerId) return;
    const size = plotSize();
    const bounds = plotView(size);
    const dx = (event.clientX - drag[0]) / (size.w - size.left - size.right) * (bounds.x1 - bounds.x0);
    const dy = (event.clientY - drag[1]) / (size.h - size.top - size.bottom) * (bounds.y1 - bounds.y0);
    view = {x0: view.x0 - dx, x1: view.x1 - dx, y0: view.y0 + dy, y1: view.y1 + dy};
    drag = [event.clientX, event.clientY, event.pointerId];
    drawPlot();
  });
  for (const kind of ["pointerup", "pointercancel", "lostpointercapture"]) {
    canvas.addEventListener(kind, () => { drag = null; });
  }
  new ResizeObserver(drawPlot).observe(canvas);
  form.addEventListener("input", rememberInputs);
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    if (defaults) run();
  });
}

async function start() {
  wireControls();
  restoreResultsFolder();
  try {
    if (recorded) {
      defaults = JSON.parse(document.querySelector("#viewer-defaults").textContent);
      const value = JSON.parse(recorded.textContent);
      restoreRun(value);
      document.querySelector("#runtime-credit").hidden = false;
      setStatus(restoreInputs() ? "Last inputs restored. Select Run simulation to use them."
        : "Edit the settings and select Run simulation.");
    } else {
      const response = await fetch("/api/defaults");
      if (!response.ok) throw new Error("Could not load the local simulator.");
      defaults = await response.json();
      applySettings(defaults);
      restoreInputs();
      if (form.checkValidity()) {
        await run();
      } else {
        setStatus("Complete the run settings and select Run simulation.");
      }
    }
  } catch (error) {
    runButton.disabled = true;
    setStatus(error.message, true);
  }
}

start();
