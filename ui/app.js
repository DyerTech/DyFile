const labels = {
  home: ["Overview", "YOUR SOVEREIGN WORKSPACE", "Good evening.", "Your files, devices and operations — in one controlled workspace.", "Recent activity", "A verified event stream will appear here when the core service is connected."],
  files: ["All files", "MANAGED LIBRARY", "Your files.", "Browse and organize files without moving or deleting your source originals.", "Library contents", "The tenant-scoped storage service is not connected. No file data is being displayed."],
  collections: ["Collections", "CURATED WORKSPACES", "Collections.", "Group work by project, purpose and workflow without changing source folders.", "Your collections", "Collections will be loaded from the authorized local service."],
  devices: ["Devices", "DEVICE CONTINUITY", "Your devices.", "Review trusted devices and their pairing state.", "Device registry", "Device discovery and synchronization remain disabled until tenant-safe storage is complete."],
  search: ["DyFind search", "INTELLIGENT RETRIEVAL", "Find anything.", "Search by name, type, origin, time, project and verified content metadata.", "Search workspace", "Search is awaiting the local index service. No external search provider is used."],
  activity: ["Activity", "AUDITABLE OPERATIONS", "Know what changed.", "Review imports, exports, access decisions and recovery events.", "Verified activity", "The audit stream will appear after the authenticated service connects."],
  storage: ["Storage health", "CAPACITY MANAGEMENT", "Storage, under control.", "Understand capacity pressure before it becomes a failure.", "Capacity overview", "Disk telemetry and capacity actions are not available in shell-only mode."],
  security: ["Security", "IDENTITY & INTEGRITY", "Security center.", "Review identity, tenant access, device trust and data integrity.", "Security posture", "The interface does not claim a verified security posture until signed service evidence is available."],
  integrations: ["Integrations", "CONTROLLED EXTENSIBILITY", "Connect with intent.", "Review isolated, capability-scoped integrations and automation pipelines.", "Integration registry", "No plugin or connector is active. Core isolation remains the default."],
  settings: ["Settings", "SYSTEM CONFIGURATION", "Your environment.", "Manage local preferences, accessibility and workspace behavior.", "Workspace settings", "Settings that affect data or security require the authenticated core service."]
};
const nav = document.querySelector("#primary-nav");
const buttons = [...document.querySelectorAll("[data-view]")];
function show(view) {
  const item = labels[view] || labels.home;
  document.querySelector("#crumb").textContent = item[0];
  document.querySelector("#eyebrow").textContent = item[1];
  document.querySelector("#page-title").textContent = item[2];
  document.querySelector("#page-description").textContent = item[3];
  document.querySelector("#panel-title").textContent = item[4];
  document.querySelector("#panel-subtitle").textContent = item[5];
  document.querySelector("#section-title").textContent = item[0];
  document.querySelector("#section-hint").textContent = "Core service disconnected";
  buttons.forEach(button => button.classList.toggle("active", button.dataset.view === view));
  document.querySelector(".empty-state strong").textContent = view === "home" ? "Waiting for your workspace" : item[0] + " is not connected";
  document.querySelector(".empty-state p").textContent = item[5];
  history.replaceState(null, "", "#" + view);
}
buttons.forEach(button => button.addEventListener("click", () => show(button.dataset.view)));
document.querySelector("#refresh-button").addEventListener("click", () => {
  const button = document.querySelector("#refresh-button");
  button.disabled = true;
  button.textContent = "↻ Checking…";
  window.setTimeout(() => {
    button.disabled = false;
    button.textContent = "↻ Refresh status";
    document.querySelector("#service-state").setAttribute("aria-label", "Core service not connected");
  }, 250);
});
document.querySelector("#theme-toggle").addEventListener("click", () => {
  document.documentElement.classList.toggle("light");
  localStorage.setItem("dyfile-theme", document.documentElement.classList.contains("light") ? "light" : "dark");
});
if (localStorage.getItem("dyfile-theme") === "light") document.documentElement.classList.add("light");
document.querySelector("#import-button").addEventListener("click", () => {});
const initial = location.hash.slice(1);
show(labels[initial] ? initial : "home");
