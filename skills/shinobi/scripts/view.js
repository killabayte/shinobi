// The page of `explore.py serve`. Every text from the repositories goes in as text, never as markup.
"use strict";

const $ = (id) => document.getElementById(id);
const ROLE = {entry: "Entry point", reads: "Reads data", writes: "Produces output"};
let info = null;
let reading = "";  // The reading of the files that this page shows. The server refuses to add to another one.
let trail = [];  // {node, label, stack, last, via, detail}
let textShown = false;

function el(tag, attrs, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs || {})) {
    if (key === "class") node.className = value;
    else if (key === "onclick") node.addEventListener("click", value);
    else node.setAttribute(key, value);
  }
  for (const child of children.flat()) {
    if (child !== null && child !== undefined && child !== false) node.append(child);
  }
  return node;
}

class Superseded extends Error {}

async function api(path, post) {
  const asked = reading;
  const response = await fetch("api/" + path + (path.includes("?") ? "&" : "?") + "reading=" + encodeURIComponent(asked),
                               {method: post ? "POST" : "GET", cache: "no-store"});
  const body = await response.json();
  if (asked !== reading) throw new Superseded();  // The page was refreshed while this answer was on its way.
  if (response.status === 409 && body.stale) {
    stale();
    throw new Error(body.error);
  }
  if (!response.ok) throw new Error(body.error || response.statusText);
  $("checked").textContent = "Current: checked against the files at " + new Date(body.checked).toLocaleTimeString() + ".";
  return body;
}

function stale() {
  document.body.classList.add("stale");
  $("stale").hidden = false;
  $("checked").textContent = "Out of date: the view does not show the files as they are now.";
  for (const button of document.querySelectorAll("main button, main input")) button.disabled = true;
}

function failed(error) {
  if (error instanceof Superseded) return;
  if (!document.body.classList.contains("stale")) $("step").replaceChildren(el("p", {class: "error"}, String(error.message || error)));
}

function siteButton(site, wide) {
  return el("button", {type: "button", class: "site", title: "Show these lines", onclick: () => source(site, wide)}, site.place);
}

function badges(row) {
  const found = [];
  for (const role of new Set((row.roles || []).map((item) => item.role))) found.push(el("span", {class: "badge " + role}, ROLE[role]));
  if (row.test) found.push(el("span", {class: "badge test"}, "Test"));
  return found;
}

function certainty(row, earlier) {
  if (row.inferred) return el("span", {class: "badge inferred"}, "Inferred: " + row.inferred);
  return el("span", {class: "badge direct"}, earlier ? "Direct, after an inferred step" : "Direct");
}

async function load() {
  info = await api("info");
  reading = info.reading;
  const repos = info.repos.map((repo) => {
    const at = repo.head ? "at commit " + repo.head.slice(0, 12) : "with no commit";
    const differ = repo.differ ? `, ${repo.differ} of the files read differ from it` : "";
    return `Repository ${repo.repo} ${repo.name} ${at}${differ}`;
  });
  $("revision").textContent = repos.join(". ") + ". Read at " + new Date(info.read_at).toLocaleString() + ".";
  $("gap-list").replaceChildren(...(info.gaps.length ? info.gaps : ["Nothing: every tracked Python and Terraform file was read."]).map((gap) => el("li", {}, gap)));
  $("legend").textContent = info.legend;
  if (!$("find").value.trim()) list(info.entries, "Entry points");
}

function list(rows, title) {
  $("list-title").textContent = title + ` (${rows.length})`;
  $("list").replaceChildren(...rows.map((row) => el("li", {},
    el("button", {type: "button", class: "node", onclick: () => start(row.node, row.label)}, row.label),
    el("span", {class: "badges"}, badges(row)),
    ...(row.roles || []).filter((role) => role.role === "entry").map((role) => el("small", {}, role.why)))));
  if (!rows.length) $("list").append(el("li", {}, "Nothing found."));
}

let searching = null;
function find() {
  clearTimeout(searching);
  searching = setTimeout(async () => {
    const text = $("find").value.trim();
    try {
      list((await api("find?q=" + encodeURIComponent(text))).rows, text ? "Definitions" : "Entry points");
    } catch (error) {
      failed(error);
    }
  }, 150);
}

function start(node, label) {
  trail = [{node, label, stack: [], last: false, via: null}];
  show();
}

function follow(row, direction) {
  trail.push({node: row.node, label: row.label, stack: row.stack, last: Boolean(row.last),
              via: {says: row.says, at: row.at, inferred: row.inferred, call: row.call, direction}});
  show();
}

async function fetchStep(step) {
  const query = `step?node=${encodeURIComponent(step.node)}&stack=${encodeURIComponent(JSON.stringify(step.stack))}&last=${step.last ? 1 : 0}`;
  step.detail = await api(query);
}

async function show() {
  const step = trail[trail.length - 1];
  try {
    await fetchStep(step);  // Every step shown is checked against the files again.
  } catch (error) {
    return failed(error);
  }
  if (step !== trail[trail.length - 1]) return;  // The reader has moved on.
  $("back").disabled = trail.length < 2;
  $("as-text").disabled = false;
  drawTrail();
  drawStep(step.detail, step);
  if (textShown) $("outline").textContent = outline();
}

function inferredBefore(index) {
  return trail.slice(1, index).some((step) => step.via && step.via.inferred);
}

function drawTrail() {
  $("trail").replaceChildren(...trail.map((step, index) => el("li", {},
    el("button", {type: "button", class: "node", "aria-current": index === trail.length - 1 ? "step" : "false",
                  onclick: () => { trail = trail.slice(0, index + 1); show(); }}, step.label),
    step.via ? el("small", {}, (step.via.direction === "back" ? "used by the step before: " : "") + step.via.says) : null)));
}

function missing(found) {
  const parts = [found.not_shown ? `${found.not_shown} more are not shown.` : "", found.cut || ""].filter(Boolean);
  return parts.length ? el("p", {class: "quiet"}, parts.join(" ")) : null;
}

function section(title, rows, empty, ...intro) {
  return el("section", {}, el("h3", {}, `${title} (${rows.length})`), ...intro,
            rows.length ? el("ul", {}, rows) : el("p", {class: "quiet"}, empty));
}

function onPath(row) {
  const index = trail.findIndex((step) => step.node === row.node && JSON.stringify(step.stack) === JSON.stringify(row.stack));
  return index < 0 ? null : el("span", {class: "badge"}, `Already step ${index + 1} of this path`);
}

function link(row, direction) {
  return el("li", {},
    el("button", {type: "button", class: "follow", onclick: () => follow(row, direction)}, direction === "back" ? "← Follow" : "Follow →"),
    " ", row.says, " ", el("span", {class: "sites"}, row.at.map((site) => siteButton(site))),
    row.also ? el("small", {}, " also at ", ...row.also.map((site) => siteButton(site)), row.more ? ` and ${row.more} more` : "") : null,
    " ", certainty(row, false),
    row.last ? el("span", {class: "badge last"}, "Only names it") : null,
    row.call ? el("span", {class: "badge"}, "Inside the module call " + row.call) : null,
    row.test ? el("span", {class: "badge test"}, "Test") : null, onPath(row));
}

function containsRow(row) {
  return el("li", {},
    el("button", {type: "button", class: "follow", onclick: () => follow(row, "inside")}, "Open ↓"),
    " ", row.label, " ", el("span", {class: "sites"}, row.at.map((site) => siteButton(site, true))),
    el("span", {class: "badges"}, badges(row)), onPath(row));
}

function drawStep(d, step) {
  const index = trail.indexOf(step);
  const parts = [el("h2", {}, d.label, " ", el("span", {class: "badges"}, badges(d)))];
  if (d.defined.length) parts.push(el("p", {}, "Defined at ", d.defined.map((site) => siteButton(site, true))));
  if (step.via && step.via.direction === "inside") {
    parts.push(el("p", {class: "arrival"}, step.via.says + "."));
  } else if (step.via) {
    parts.push(el("p", {class: "arrival"}, "Reached because ", step.via.says, " at ", step.via.at.map((site) => siteButton(site)), " ",
                  certainty(step.via, inferredBefore(index)), step.via.call ? ` Inside the module call ${step.via.call}.` : ""));
  }
  const roles = d.roles.map((role) => el("li", {}, el("strong", {}, ROLE[role.role] + ": "), role.why,
    role.at ? el("span", {}, " at ", siteButton(siteOf(role.at))) : null, role.inferred ? ` (inferred ${role.inferred})` : ""));
  parts.push(el("h3", {}, "What this step does"));
  parts.push(roles.length ? el("ul", {}, roles) : el("p", {class: "quiet"}, "No entry, data source or output found in its own lines."));
  parts.push(d.says ? el("blockquote", {}, "The code says: “", d.says, "”") : el("p", {class: "quiet"}, "The code has no docstring here."));
  if (d.stops) parts.push(el("p", {class: "note"}, d.stops, " ", el("button", {type: "button", onclick: () => start(d.node, d.label)}, "Start here")));
  if (d.contains.length) {
    parts.push(section("Contains", d.contains.map(containsRow), "", d.contains_not_shown ? el("p", {class: "quiet"}, `${d.contains_not_shown} more are not shown.`) : null));
  }
  parts.push(section("Uses", d.uses.map((row) => link(row, "forward")), d.stops ? "Not followed." : "Nothing that the graph can see."));
  parts.push(section("Used by", d.used_by.map((row) => link(row, "back")), d.stops ? "Not followed." : "Nothing that the graph can see."));
  parts.push(section("Open ends", d.open_ends.map((row) => el("li", {}, siteButton(row.at), " ",
    el("code", {}, row.text), " ", row.call ? "an unresolved call: " : "", row.why)),
    "None in its own lines.", el("p", {class: "quiet"}, "Uses that the source does not settle. No path goes through them.")));
  parts.push(section("Tests with a static path to this step", d.tests.rows.map((row) => el("li", {},
    el("button", {type: "button", class: "node", onclick: () => start(row.node, row.label)}, row.label),
    row.inferred ? ` (inferred: ${row.inferred})` : "",
    el("ol", {}, row.path.map((hop) => el("li", {}, hop.says, " ", siteButton(hop.at)))))),
    "None found.", el("p", {class: "quiet"}, info.tests_note), missing(d.tests)));
  parts.push(section("Text mentions in tests", d.mentions.rows.map((row) => el("li", {}, siteButton(row.at, false), " in ", row.in, ": ",
    el("code", {}, row.text))), "None found.", el("p", {class: "quiet"}, info.mentions_note), missing(d.mentions)));
  $("step").replaceChildren(...parts);
}

function siteOf(text) {
  const match = /^(?:(\d+):)?(.*):(\d+)(?:-(\d+))?$/.exec(text);
  const repo = match[1] || "1";
  return {place: match[1] && info.repos.length > 1 ? text : text.replace(/^\d+:/, ""), file: `${repo}:${match[2]}`,
          start: Number(match[3]), end: Number(match[4] || match[3])};
}

async function source(site, whole) {
  const first = whole ? site.start : Math.max(1, site.start - 6);
  const last = whole ? site.end : site.end + 6;
  try {
    const body = await api(`source?file=${encodeURIComponent(site.file)}&start=${first}&end=${last}`);
    $("source-title").textContent = `${body.label}, lines ${body.start}–${body.end}`;
    $("lines").replaceChildren(...body.lines.map(([number, text]) => el("li", {
      class: !whole && number >= site.start && number <= site.end ? "hit" : "", value: String(number)}, el("code", {}, text || " "))));
    $("source").hidden = false;
    const hit = $("lines").querySelector(".hit") || $("lines").firstChild;
    if (hit) hit.scrollIntoView({block: "nearest"});
  } catch (error) {
    failed(error);
  }
}

function outline() {
  const lines = [];
  trail.forEach((step, index) => {
    const d = step.detail;
    lines.push(`${index + 1}. ` + (step.via ? `${step.via.says} · ${step.via.at.map((site) => site.place).join(", ")}` +
      (step.via.direction === "inside" ? "" : step.via.inferred ? " · inferred: " + step.via.inferred :
        inferredBefore(index) ? " · direct, after an inferred step" : " · direct")
      : d ? d.label + (d.defined.length ? " · defined at " + d.defined.map((site) => site.place).join(", ") : "") : step.label));
    if (!d) return;
    for (const role of d.roles) lines.push(`   ${ROLE[role.role]}: ${role.why}` + (role.at ? ` at ${siteOf(role.at).place}` : "") + (role.inferred ? ` (inferred ${role.inferred})` : ""));
    if (d.says) lines.push(`   The code says: “${d.says}”`);
    for (const row of d.open_ends.slice(0, 3)) lines.push(`   ? ${row.call ? "an unresolved call" : "an open end"} at ${row.at.place}: ${row.text} (${row.why})`);
    for (const row of d.tests.rows.slice(0, 3)) lines.push(`   Test with a static path: ${row.label}`);
    for (const row of d.mentions.rows.slice(0, 3)) lines.push(`   Text mention in a test: ${row.at.place} in ${row.in}`);
  });
  return lines.join("\n") + "\n";
}

async function refresh() {
  $("refresh").disabled = true;
  try {
    reading = (await api("refresh", true)).reading;
    // Links and lines of the old reading may be gone: start again instead of showing them as current.
    trail = [];
    textShown = false;
    $("outline").hidden = true;
    $("outline").textContent = "";
    $("as-text").setAttribute("aria-pressed", "false");
    $("as-text").textContent = "Show as text";
    $("source").hidden = true;
    $("lines").replaceChildren();
    $("trail").replaceChildren();
    $("step").replaceChildren(el("p", {}, "The files were read again. Choose a step to start."));
    document.body.classList.remove("stale");
    $("stale").hidden = true;
    for (const button of document.querySelectorAll("main button, main input")) button.disabled = false;
    $("back").disabled = true;
    $("as-text").disabled = true;
    await load();
    if ($("find").value.trim()) find();
  } catch (error) {
    failed(error);
  } finally {
    $("refresh").disabled = false;
  }
}

document.addEventListener("DOMContentLoaded", () => {
  $("find").addEventListener("input", find);
  $("back").addEventListener("click", () => { if (trail.length > 1) { trail.pop(); show(); } });
  $("as-text").addEventListener("click", () => {
    textShown = !textShown;
    $("as-text").setAttribute("aria-pressed", String(textShown));
    $("as-text").textContent = textShown ? "Hide the text" : "Show as text";
    $("outline").hidden = !textShown;
    if (textShown) $("outline").textContent = outline();
  });
  $("refresh").addEventListener("click", refresh);
  load().catch(failed);
});
