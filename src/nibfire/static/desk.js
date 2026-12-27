"use strict";
const el = id => document.getElementById(id);
const controls = ["projects", "create", "start", "refresh", "build", "undo", "redo", "review", "value", "parameter", "words"];
let token = location.hash.slice(1) || sessionStorage.getItem("session");
history.replaceState(null, "", "/");
let current, pending, fonts = [];

function status(text, error = false) {
  el("status").textContent = text;
  el("status").classList.toggle("error", error);
}

async function run(task) {
  controls.forEach(id => el(id).disabled = true);
  try {
    await task();
  } catch (err) {
    status(err.message, true);
  } finally {
    controls.forEach(id => el(id).disabled = false);
    el("refresh").disabled = !el("projects").value;
    el("build").disabled = !current;
  }
}

async function api(action, args = {}) {
  const response = await fetch("/api", {
    method:"POST",
    headers:{"Content-Type":"application/json", "X-Forge-Token":token},
    body:JSON.stringify({action, ...args})
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error);
  return data;
}

function snapshot() {
  return {project:current.project, revision:current.revision};
}

function selectParameter() {
  const key = el("parameter").value;
  const old = key === "bridge" ? current.bridge : current.styles[key].stroke.stem_width;
  el("old").textContent = "Current value · " + old;
  el("value").value = old;
}

function sample() {
  const text = el("words").value;
  const missing = [...new Set([...text].filter(char => !current.coverage.includes(char)))];
  if (!text.trim()) throw new Error("Enter at least one letter.");
  if (missing.length) throw new Error("Unsupported characters · " + missing.join(" "));
  return text;
}

function showSample(text) {
  document.querySelectorAll("article p").forEach(p => p.textContent = text);
  el("proofs").hidden = false;
  el("waiting").hidden = true;
  status("Both builds validated · " + current.revision.slice(0,12));
}

async function build() {
  const text = sample();
  status("Building and validating Text and Display…");
  const result = await api("proof", {...snapshot(), text});
  const pair = await Promise.all(["text","display"].map(async key => {
    const cut = result.cuts[key];
    const bytes = Uint8Array.from(atob(cut.ttf), c => c.charCodeAt(0));
    return new FontFace("Proof" + cut.id, bytes).load();
  }));
  fonts.forEach(face => document.fonts.delete(face));
  fonts = pair;
  pair.forEach((face, i) => {
    const key = ["text", "display"][i];
    const box = el(key);
    document.fonts.add(face);
    box.querySelector("p").style.fontFamily = face.family;
    box.querySelector("code").textContent = result.cuts[key].id;
    box.querySelector("small").textContent = current.styles[key].stroke.stem_width + " unit stems";
  });
  showSample(text);
}

async function openProject(project) {
  current = null;
  fonts.forEach(face => document.fonts.delete(face));
  fonts = [];
  el("desk").hidden = el("proofs").hidden = true;
  el("waiting").hidden = false;
  current = await api("inspect", {project});
  el("family").textContent = current.styles.text.family;
  const names = new Intl.DisplayNames(["en"], {type: "language"});
  el("profiles").replaceChildren(...current.profiles.map(profile => {
    const item = document.createElement("li");
    item.textContent = names.of(profile.language) + " · " + profile.covered + "/" + profile.required;
    if (!profile.complete) item.textContent += " · Missing " + profile.missing_characters.join(" ");
    return item;
  }));
  el("coverage").textContent = current.coverage.join(" ");
  el("revision").textContent = current.revision;
  el("parameter").querySelector("[value=bridge]").disabled = current.bridge === null;
  if (current.bridge === null) el("parameter").value = "display";
  selectParameter();
  el("desk").hidden = false;
  await build();
}

async function catalog(preferred) {
  const {projects, families} = await api("list");
  el("starter").replaceChildren(...Object.entries(families).map(([id, name]) => new Option(name, id)));
  el("projects").replaceChildren(...projects.map(name => new Option(name, name)));
  el("projects").hidden = !projects.length;
  el("empty").hidden = !!projects.length;
  if (preferred) el("projects").value = preferred;
  if (projects.length) await openProject(el("projects").value);
  else status("Workspace ready · No projects yet");
}

el("projects").onchange = () => run(() => openProject(el("projects").value));
el("refresh").onclick = () => run(() => catalog(el("projects").value));
el("build").onclick = () => run(build);
el("start").onclick = el("create").onclick = () => el("newProject").showModal();
el("cancel").onclick = () => el("newProject").close();
el("starter").onchange = () => {
  if ([...el("starter").options].some(option => option.value === el("newName").value))
    el("newName").value = el("starter").value;
};
el("init").onsubmit = event => {
  event.preventDefault();
  el("newProject").close();
  run(async () => {
    const project = el("newName").value;
    await api("init", {project, family: el("starter").value, extended: el("extended").checked});
    await catalog(project);
  });
};
el("words").oninput = () => {
  try {
    const words = sample();
    if (fonts.length) showSample(words);
  } catch (err) {
    el("proofs").hidden = true;
    status(err.message, true);
  }
};
el("size").oninput = () => {
  const size = el("size").value;
  el("px").textContent = size + " px";
  document.documentElement.style.setProperty("--size", size + "px");
};
el("parameter").onchange = selectParameter;
el("review").onclick = () => run(async () => {
  const key = el("parameter").value;
  const path = key === "bridge" ? "/glyphs/H/bridge/y" : "/" + key + "/stroke/stem_width";
  const changes = [{path, value:el("value").valueAsNumber}];
  if (!Number.isInteger(changes[0].value)) throw new Error("Enter a whole number.");
  const data = {...snapshot(), changes};
  const proposal = await api("propose", data);
  const diff = proposal.diff[0];
  el("difference").textContent = diff.path + " · " + diff.old + " → " + diff.value + ". Affects " + proposal.affected_styles.join(" and ") + ".";
  pending = data;
  el("confirm").showModal();
});
el("reject").onclick = () => el("confirm").close();
el("save").onclick = () => {
  el("confirm").close();
  run(async () => {
    status("Saving the reviewed change…");
    await api("apply", {...pending, confirm:true});
    await openProject(current.project);
  });
};
for (const action of ["undo","redo"]) el(action).onclick = () => {
  if (!window.confirm("Confirm " + action + " for " + current.project + "?")) return;
  run(async () => {
    status("Restoring the selected revision…");
    await api(action, {...snapshot(), confirm:true});
    await openProject(current.project);
  });
};

run(async () => {
  if (!sessionStorage.getItem("session") || token !== sessionStorage.getItem("session")) {
    token = (await api("connect")).token;
    sessionStorage.setItem("session", token);
  }
  await catalog();
});
