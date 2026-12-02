"use strict";
const names = {
  "expanded-combined": "BantayDNS Expanded Combined", "philippine-combined": "Philippine Combined",
  "philippine-adult": "Philippine Adult", "philippine-gambling": "Philippine Gambling",
  "global-combined": "Global Combined", "global-adult": "Global Adult",
  "global-gambling": "Global Gambling", "global-nsfw": "Global NSFW"
};
const formats = {txt:"TXT",json:"JSON",csv:"CSV",jsonl:"JSONL",hosts:"Hosts",adguard:"AdGuard DNS",rpz:"BIND RPZ",dnsmasq:"dnsmasq",unbound:"Unbound"};
const byId = id => document.getElementById(id);
const number = new Intl.NumberFormat("en-PH");
const date = new Intl.DateTimeFormat("en-PH", {dateStyle:"medium",timeZone:"Asia/Manila"});
let metadata, current;

const nav = document.querySelector(".top nav");
const menu = nav.querySelector(".menu-toggle");
const links = byId("site-links");
const narrow = matchMedia("(max-width: 755px)");
const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");

function setMenu(open) {
  nav.toggleAttribute("data-open", open);
  menu.setAttribute("aria-expanded", String(open));
  menu.textContent = open ? "Close menu" : "Menu";
}

function syncMenu() {
  nav.toggleAttribute("data-menu", narrow.matches);
  menu.hidden = !narrow.matches;
  setMenu(false);
}

menu.addEventListener("click", () => setMenu(menu.getAttribute("aria-expanded") !== "true"));
narrow.addEventListener("change", syncMenu);
syncMenu();

function updateLocation() {
  const sections = ["#home", "#downloads", "#about"];
  const selected = sections.includes(location.hash) ? location.hash : "#home";
  for (const link of links.querySelectorAll('a[href^="#"]')) {
    if (link.hash === selected) link.setAttribute("aria-current", "location");
    else link.removeAttribute("aria-current");
  }
}

links.addEventListener("click", event => {
  const link = event.target.closest('a[href^="#"]');
  if (!link || !narrow.matches) return;
  setMenu(false);
  const destination = document.querySelector(link.hash);
  destination.tabIndex = -1;
  destination.focus({preventScroll: true});
});
nav.addEventListener("keydown", event => {
  if (event.key !== "Escape" || !nav.hasAttribute("data-open")) return;
  setMenu(false);
  menu.focus();
});
window.addEventListener("hashchange", updateLocation);
updateLocation();

function selectOptions(select, values) {
  select.replaceChildren(...values.map(([key, label]) => new Option(label, key)));
  select.disabled = values.length === 0;
}
function releaseUrl(value) {
  const url = new URL(value);
  if (url.origin !== "https://github.com" || !url.pathname.startsWith("/jervilangelo/bantaydns/releases/")) {
    throw new Error("Unexpected download URL");
  }
  return url.href;
}
function renderFile() {
  const dataset = metadata.datasets[byId("dataset").value];
  const file = dataset.formats[byId("format").value];
  current = releaseUrl(file.latest_url);
  byId("download").href = releaseUrl(file.url);
  byId("download").hidden = false;
  byId("copy").disabled = false;
  byId("copy-state").textContent = "";
  byId("link-label").hidden = true;
  const sizes = file.bytes >= 1048576 ? (file.bytes / 1048576).toFixed(1) + " MiB"
    : file.bytes >= 1024 ? (file.bytes / 1024).toFixed(1) + " KiB" : number.format(file.bytes) + " bytes";
  const details = [
    ["Hostnames", number.format(file.count)], ["Version", metadata.version], ["File size", sizes],
    ["Updated", date.format(new Date(metadata.updated_at))],
    ["Matching", file.scope === "explicit" ? "Exact hosts and explicit subtree rules" : "Exact hostnames; subtree rules are omitted"],
    ["License", dataset.license]
  ];
  byId("details").replaceChildren(...details.flatMap(([label, value]) => {
    const dt = document.createElement("dt"), dd = document.createElement("dd");
    dt.textContent = label; dd.textContent = value;
    return [dt, dd];
  }));
  byId("details").hidden = false;
}

function animateDetails() {
  if (!reducedMotion.matches) {
    byId("details").getAnimations().forEach(animation => animation.cancel());
    byId("details").animate([{opacity: .6, transform: "translateY(3px)"}, {opacity: 1, transform: "none"}],
      {duration: 190, easing: "ease-out"});
  }
}
function renderDataset() {
  const available = metadata.datasets[byId("dataset").value].formats;
  selectOptions(byId("format"), Object.entries(formats).filter(([key]) => available[key]));
  renderFile();
}
byId("dataset").addEventListener("change", () => { renderDataset(); animateDetails(); });
byId("format").addEventListener("change", () => { renderFile(); animateDetails(); });
byId("copy").addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(current);
    byId("copy-state").textContent = "Latest-release URL copied.";
  } catch {
    byId("link").value = current;
    byId("link-label").hidden = false;
    byId("link").select();
    byId("copy-state").textContent = "Select and copy the URL below.";
  }
});
fetch("./dataset.json").then(response => {
  if (!response.ok) throw new Error("Dataset metadata unavailable");
  return response.json();
}).then(result => {
  if (!result.version || !result.datasets || !result.statistics ||
      !["total","adult","gambling","philippine_verified"].every(key => Number.isSafeInteger(result.statistics[key]))) {
    throw new Error("Invalid dataset metadata");
  }
  metadata = result;
  for (const key of ["total","adult","gambling","philippine_verified"]) {
    byId(key).textContent = number.format(metadata.statistics[key]);
  }
  byId("release-state").textContent = metadata.version;
  byId("updated").textContent = "Last successful update " + date.format(new Date(metadata.updated_at));
  byId("stats").hidden = false;
  byId("stats").closest(".status").setAttribute("data-loaded", "");
  selectOptions(byId("dataset"), Object.entries(names).filter(([key]) => metadata.datasets[key]));
  if (!byId("dataset").disabled) renderDataset();
}).catch(() => {
  byId("release-state").textContent = "Dataset statistics are temporarily unavailable.";
  byId("stats").hidden = true;
  byId("updated").textContent = "";
  byId("download").hidden = true;
  byId("copy").disabled = true;
  byId("dataset").disabled = true;
  byId("format").disabled = true;
});
