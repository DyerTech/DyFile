const labels = {
  home: ["Overview", "YOUR SOVEREIGN WORKSPACE", "Your workspace.", "Your files, library health and operations — in one controlled workspace.", "Library overview", "Live values are loaded only from the authenticated local service."],
  files: ["All files", "MANAGED LIBRARY", "Your files.", "Browse the assets copied into this encrypted local library.", "Managed assets", "These are library records, not a scan of your original source folders."],
  collections: ["Collections", "CURATED WORKSPACES", "Collections.", "Virtual groupings will be available when the collection service is implemented.", "Collections", "Collection management is not part of this read-only vertical slice."],
  devices: ["Devices", "DEVICE CONTINUITY", "Your devices.", "Review trusted devices and their pairing state.", "Device registry", "DyMesh pairing and synchronization are not enabled in this release."],
  search: ["DyFind search", "INTELLIGENT RETRIEVAL", "Find your files.", "Search managed assets by filename using the local encrypted library catalog.", "Search workspace", "This increment implements filename search only; semantic and content search remain future work."],
  activity: ["Activity", "AUDITABLE OPERATIONS", "Know what changed.", "Review integrity evidence from the local audit chain.", "Audit verification", "This increment verifies the chain; it does not yet expose an event timeline."],
  storage: ["Storage health", "CAPACITY MANAGEMENT", "Storage, under control.", "Review current managed library and disk capacity.", "Capacity overview", "Predictive capacity analysis is not implemented in this increment."],
  security: ["Security", "IDENTITY & INTEGRITY", "Security center.", "Review local service authentication and audit-chain integrity.", "Security posture", "A valid audit chain is not a complete security certification."],
  integrations: ["Integrations", "CONTROLLED EXTENSIBILITY", "Connect with intent.", "Review isolated, capability-scoped integrations and automation pipelines.", "Integration registry", "No plugin or connector is active. Core isolation remains the default."],
  settings: ["Settings", "SYSTEM CONFIGURATION", "Your environment.", "Manage local preferences, accessibility and workspace behavior.", "Workspace settings", "Security-sensitive settings are not exposed by this read-only service."]
};
const buttons = [...document.querySelectorAll("[data-view]")];
const tokenKey = "dyfile-local-token";
let token = sessionStorage.getItem(tokenKey);
let activeView = "home";
const byId = id => document.getElementById(id);
function setState(connected, message) {
  const state = byId("service-state");
  state.lastChild.textContent = message;
  state.classList.toggle("connected", connected);
  byId("connect-button").textContent = connected ? "Disconnect" : "Connect local service";
}
async function api(path) {
  const response = await fetch(path, {headers: {"Authorization": "Bearer " + token}, cache: "no-store"});
  if (!response.ok) throw new Error(response.status === 401 ? "Service token rejected." : "Local service request failed (" + response.status + ").");
  return response.json();
}
function formatBytes(value) {
  if (!Number.isFinite(value) || value < 0) return "—";
  if (value < 1024) return value + " B";
  const units = ["KB", "MB", "GB", "TB", "PB"];
  let n = value, i = -1;
  do { n /= 1024; i++; } while (n >= 1024 && i < units.length - 1);
  return n.toFixed(1) + " " + units[i];
}
function clearPanel() {
  const panel = document.querySelector(".main-panel");
  panel.querySelector(".asset-results")?.remove();
  panel.querySelector(".empty-state")?.remove();
}
function showEmpty(message) {
  clearPanel();
  const state = document.createElement("div");
  state.className = "empty-state";
  const strong = document.createElement("strong");
  strong.textContent = "No data to display";
  const p = document.createElement("p");
  p.textContent = message;
  state.append(strong, p);
  document.querySelector(".main-panel").append(state);
}
function renderAssets(payload) {
  clearPanel();
  const wrap = document.createElement("div");
  wrap.className = "asset-results";
  const search = document.createElement("input");
  search.className = "asset-search";
  search.type = "search";
  search.placeholder = "Filter managed filenames…";
  search.setAttribute("aria-label", "Filter managed filenames");
  const summary = document.createElement("div");
  summary.className = "asset-summary";
  summary.textContent = payload.count + " managed asset" + (payload.count === 1 ? "" : "s") + (payload.truncated ? " · first 500 shown" : "");
  const list = document.createElement("div");
  list.className = "asset-list";
  const draw = items => {
    list.replaceChildren();
    if (!items.length) {
      const empty = document.createElement("p");
      empty.className = "muted";
      empty.textContent = "No matching managed assets.";
      list.append(empty);
      return;
    }
    for (const asset of items) {
      const row = document.createElement("div");
      row.className = "asset-row";
      const name = document.createElement("strong");
      name.textContent = asset.name;
      const meta = document.createElement("small");
      meta.textContent = formatBytes(asset.size) + " · " + asset.asset_id.slice(0, 12);
      const actions = document.createElement("div");
      actions.className = "asset-actions";
      const exportButton = document.createElement("button");
      exportButton.type = "button";
      exportButton.className = "button secondary asset-export";
      exportButton.textContent = "Export";
      exportButton.addEventListener("click", () => downloadAsset(asset, exportButton));
      actions.append(exportButton);
      row.append(name, meta, actions);
      list.append(row);
    }
  };
  draw(payload.items);
  search.addEventListener("input", () => {
    const q = search.value.toLocaleLowerCase();
    draw(payload.items.filter(item => item.name.toLocaleLowerCase().includes(q)));
  });
  wrap.append(search, summary, list);
  document.querySelector(".main-panel").append(wrap);
}
async function downloadAsset(asset, button) {
  if (!token) return;
  const original = button.textContent;
  button.disabled = true;
  button.textContent = "Verifying…";
  try {
    const response = await fetch("/v1/assets/" + encodeURIComponent(asset.asset_id) + "/export", {
      headers: {"Authorization": "Bearer " + token},
      cache: "no-store"
    });
    if (!response.ok) throw new Error("Export failed (" + response.status + ").");
    const blob = await response.blob();
    if (blob.size !== asset.size) throw new Error("Export length did not match the library manifest.");
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = asset.name;
    document.body.append(anchor);
    anchor.click();
    anchor.remove();
    setTimeout(() => URL.revokeObjectURL(url), 30000);
    button.textContent = "Exported";
  } catch (error) {
    window.alert(error.message);
    button.textContent = original;
  } finally {
    button.disabled = false;
  }
}
async function refresh() {
  if (!token) {
    setState(false, "Core service not connected");
    return;
  }
  try {
    const [stats, audit, assets] = await Promise.all([api("/v1/status"), api("/v1/audit/verify"), api("/v1/assets")]);
    byId("metric-assets").textContent = String(stats.assets);
    byId("metric-objects").textContent = String(stats.unique_objects);
    byId("metric-storage").textContent = formatBytes(stats.logical_bytes);
    byId("metric-audit").textContent = audit.valid ? "Valid" : "Failed";
    byId("metric-audit").classList.toggle("audit-failed", !audit.valid);
    setState(true, "Local service connected");
    byId("section-hint").textContent = "Authenticated local library · " + new Date().toLocaleTimeString();
    if (activeView === "files" || activeView === "search") renderAssets(assets);
  } catch (error) {
    token = null;
    sessionStorage.removeItem(tokenKey);
    setState(false, "Service unavailable");
    showEmpty(error.message);
  }
}
function show(view) {
  const item = labels[view] || labels.home;
  activeView = labels[view] ? view : "home";
  byId("crumb").textContent = item[0];
  byId("eyebrow").textContent = item[1];
  byId("page-title").textContent = item[2];
  byId("page-description").textContent = item[3];
  byId("panel-title").textContent = item[4];
  byId("panel-subtitle").textContent = item[5];
  byId("section-title").textContent = item[0];
  buttons.forEach(button => button.classList.toggle("active", button.dataset.view === activeView));
  history.replaceState(null, "", "#" + activeView);
  if (activeView === "files" || activeView === "search") refresh();
  else if (!token) showEmpty(item[5]);
  else if (activeView !== "home") showEmpty(item[5]);
}
buttons.forEach(button => button.addEventListener("click", () => show(button.dataset.view)));
document.querySelectorAll(".quick-link").forEach(button => button.addEventListener("click", () => show(button.dataset.view)));
byId("connect-button").addEventListener("click", async () => {
  if (token) {
    token = null;
    sessionStorage.removeItem(tokenKey);
    setState(false, "Core service not connected");
    byId("metric-assets").textContent = "—";
    byId("metric-objects").textContent = "—";
    byId("metric-storage").textContent = "—";
    byId("metric-audit").textContent = "Unverified";
    showEmpty("Disconnected. Stop the local service to revoke its one-time token.");
    return;
  }
  const supplied = window.prompt("Paste the one-time token printed by dyfile serve on this device. It is kept only for this browser tab.");
  if (!supplied) return;
  token = supplied.trim();
  try {
    await api("/v1/status");
    sessionStorage.setItem(tokenKey, token);
    await refresh();
    show(activeView);
  } catch (error) {
    token = null;
    setState(false, error.message);
    window.alert(error.message);
  }
});
byId("import-button").addEventListener("click", () => {
  if (!token) return;
  const picker = document.createElement("input");
  picker.type = "file";
  picker.multiple = true;
  picker.addEventListener("change", async () => {
    const files = [...(picker.files || [])];
    if (!files.length) return;
    const button = byId("import-button");
    button.disabled = true;
    try {
      for (const file of files) {
        if (file.size > 256 * 1024 * 1024) throw new Error(file.name + " exceeds the 256 MiB per-file import limit.");
        button.textContent = "Importing " + file.name + "…";
        const response = await fetch("/v1/import", {
          method: "POST",
          headers: {
            "Authorization": "Bearer " + token,
            "Content-Type": "application/octet-stream",
            "X-DyFile-Filename": encodeURIComponent(file.name)
          },
          body: file,
          cache: "no-store"
        });
        if (!response.ok) {
          const problem = await response.json().catch(() => ({}));
          throw new Error("Import failed for " + file.name + ": " + (problem.error || response.status));
        }
      }
      await refresh();
      show("files");
    } catch (error) {
      window.alert(error.message);
    } finally {
      button.textContent = "＋ Import files";
      button.disabled = !token;
    }
  }, {once: true});
  picker.click();
});
byId("refresh-button").addEventListener("click", refresh);
byId("theme-toggle").addEventListener("click", () => {
  document.documentElement.classList.toggle("light");
  localStorage.setItem("dyfile-theme", document.documentElement.classList.contains("light") ? "light" : "dark");
});
if (localStorage.getItem("dyfile-theme") === "light") document.documentElement.classList.add("light");
setState(false, "Core service not connected");
show(labels[location.hash.slice(1)] ? location.hash.slice(1) : "home");
if (token) refresh();
