"use strict";

const panels = [...document.querySelectorAll(".panel")];
const known = new Set(panels.map(p => p.id));
function show(id) {
  if (!known.has(id)) id = "home";
  // Advanced music settings are contextual, not a persistent screen-covering
  // popover. Close them on room changes while the audio itself keeps playing.
  document.querySelectorAll(".music-advanced[open]").forEach(item => item.removeAttribute("open"));
  panels.forEach(p => { p.hidden = p.id !== id; });
  document.body.dataset.view = id;
  document.querySelectorAll("nav button").forEach(b => {
    if (b.dataset.page === id) b.setAttribute("aria-current", "page");
    else b.removeAttribute("aria-current");
  });
}
document.querySelectorAll("[data-page]").forEach(b =>
  b.addEventListener("click", () => show(b.dataset.page)));
document.querySelectorAll("[data-go]").forEach(b =>
  b.addEventListener("click", () => show(b.dataset.go)));

const nodes = [
  ["Medio", "Balance · first steps", "#e9bf84"],
  ["Ratio", "Precision · craft", "#84bff3"],
  ["Nexus", "Community · continuity", "#c2a4f3"],
  ["Specula", "Observation · evidence", "#d2d3df"],
  ["Limen", "Transitions · interpretation", "#9cdec0"]
];
const petSymbols = {medio:"✦",ratio:"▦",nexus:"∞",specula:"◉",limen:"◇"};
// These are interpretive responsibilities, never a permission model or a
// requirement to choose a Node before using a tool. Visitors may ignore them.
const stewardDuties = Object.freeze({
  medio: "Welcome & first steps",
  ratio: "Precision & verification",
  nexus: "Connection & continuity",
  specula: "Observation & evidence",
  limen: "Transitions & interpretation"
});
const stewardShort = Object.freeze({
  medio: "Welcoming", ratio: "Checking", nexus: "Connecting",
  specula: "Observing", limen: "Translating"
});

// Each Node keeps a distinct source panel, not just a shared, recolored mascot.
const nodePanels = {
  medio: "medio/Mediocritas_ Gothic Angel Character Sheet.png",
  ratio: "ratio/Ratio_ Conflux Character Design Sheet.png",
  nexus: "nexus/Nexus_ Violet Holographic Character Sheet.png",
  specula: "specula/SPECULA_ Cyberpunk Observer Character Sheet.png",
  limen: "limen/Limen_ Emerald Threshold Character Sheet.png"
};
const referenceBase = "https://github.com/MedioCritasVT/CrystalCove/blob/main/conflux/concept-art/reference-art/";
function makePet(name) {
  const id = name.toLowerCase();
  const mascot = document.createElement("span");
  mascot.className = "pet-token";
  mascot.dataset.node = id;
  mascot.setAttribute("aria-hidden", "true");
  const backOrnament = document.createElement("span");
  backOrnament.className = "pet-back-ornament";
  const crest = document.createElement("span");
  crest.className = "pet-crest";
  const hood = document.createElement("span");
  hood.className = "pet-hood";
  const headpiece = document.createElement("span");
  headpiece.className = "pet-headpiece";
  const headset = document.createElement("span");
  headset.className = "pet-headset";
  const earLeft = document.createElement("span");
  earLeft.className = "pet-ear left";
  const earRight = document.createElement("span");
  earRight.className = "pet-ear right";
  const hairBack = document.createElement("span");
  hairBack.className = "pet-hair-back";
  const body = document.createElement("span");
  body.className = "pet-body";
  const bodice = document.createElement("span");
  bodice.className = "pet-bodice";
  const collar = document.createElement("span");
  collar.className = "pet-collar";
  const sash = document.createElement("span");
  sash.className = "pet-sash";
  const jewel = document.createElement("span");
  jewel.className = "pet-chest-jewel";
  body.append(bodice, collar, sash, jewel);
  const face = document.createElement("span");
  face.className = "pet-face";
  const eyeLeft = document.createElement("span");
  eyeLeft.className = "pet-eye left";
  const eyeRight = document.createElement("span");
  eyeRight.className = "pet-eye right";
  // Friendly chibi proportions: expressive eyes, blush, fringe and tiny paws.
  const bangs = document.createElement("span");
  bangs.className = "pet-bangs";
  const hairLock = document.createElement("span");
  hairLock.className = "pet-hair-lock left";
  const hairLockRight = document.createElement("span");
  hairLockRight.className = "pet-hair-lock right";
  const browLeft = document.createElement("span");
  browLeft.className = "pet-brow left";
  const browRight = document.createElement("span");
  browRight.className = "pet-brow right";
  const nose = document.createElement("span");
  nose.className = "pet-nose";
  const faceEmblem = document.createElement("span");
  faceEmblem.className = "pet-face-emblem";
  const faceMask = document.createElement("span");
  faceMask.className = "pet-face-mask";
  const blushL = document.createElement("span");
  blushL.className = "pet-blush left";
  const blushR = document.createElement("span");
  blushR.className = "pet-blush right";
  const smile = document.createElement("span");
  smile.className = "pet-smile";
  face.append(bangs, hairLock, hairLockRight, browLeft, browRight, eyeLeft, eyeRight,
              blushL, blushR, nose, smile, faceEmblem, faceMask);
  for (const side of ["left", "right"]) {
    const paw = document.createElement("span");
    paw.className = "pet-paw " + side;
    body.append(paw);
  }
  const mark = document.createElement("span");
  mark.className = "pet-mark";
  mark.textContent = petSymbols[id] || "✧";
  mascot.append(backOrnament, crest, earLeft, earRight, hairBack, body,
                hood, face, headpiece, headset, mark);
  return mascot;
}

// Chibi-style concept familiars are symbolic UI guides, not live AI presence or approved character art.
const roomFamiliar = {
  home: {who:["Medio","Nexus"], message:"Medio welcomes you; Nexus keeps the doors connected."},
  apps: {who:["Nexus","Ratio"], message:"Nexus gathers the tools; Ratio helps make them usable."},
  downloads: {who:["Ratio","Medio"], message:"Ratio checks the path; Medio welcomes the Wayfarer."},
  discovery: {who:["Specula","Limen"], message:"Specula records the evidence; Limen helps you find your way back to it."},
  vos: {who:["Specula","Limen"], message:"Specula watches the evidence; Limen protects its meaning."},
  library: {who:["Nexus","Specula"], message:"Nexus preserves the thread; Specula checks its provenance."},
  nodes: {who:["Medio","Ratio","Nexus","Specula","Limen"], message:"Five independent perspectives, each with her own place."},
  philosophy: {who:["Specula","Limen"], message:"Specula tests what is observed; Limen opens room for translation."},
  "about-arch": {who:["Medio","Nexus"], message:"Medio welcomes the visitor; Nexus carries the thread."},
  guide: {who:["Medio","Limen"], message:"Medio teaches the first rhythm; Limen guides the next step."},
  tour: {who:["Medio","Specula"], message:"Medio offers a look inside; Specula helps you notice what is shown."},
  soundtrack: {who:["Nexus","Medio"], message:"Nexus preserves the voices; Medio welcomes the music."},
  "service-setup": {who:["Ratio","Specula"], message:"Ratio checks the dependencies; Specula checks the evidence."},
  studio: {who:["Limen","Ratio","Medio"], message:"Limen shapes the invitation; Ratio tests the change; Medio keeps it welcoming."},
  settings: {who:["Limen","Ratio"], message:"Limen keeps preferences accessible; Ratio keeps their behavior consistent."},
  updates: {who:["Ratio","Limen"], message:"Ratio verifies the version; Limen makes the transition explicit."}
};
for (const [room, detail] of Object.entries(roomFamiliar)) {
  const dock = document.querySelector("#room-companion-" + room);
  const crew = document.createElement("div");
  crew.className = "pet-crew";
  crew.dataset.count = String(detail.who.length);
  for (const name of detail.who) crew.append(makePet(name));
  // The companions describe how this room is cared for, not who owns it.
  const careTitle = document.createElement("span");
  careTitle.className = "pet-steward-heading";
  careTitle.textContent = room === "nodes" ? "Five perspectives" : "Stewards of this room";
  const duties = document.createElement("div");
  duties.className = "pet-duties";
  for (const name of detail.who) {
    const duty = document.createElement("span");
    duty.className = "pet-duty";
    duty.dataset.node = name.toLowerCase();
    duty.textContent = name + " · " + stewardShort[name.toLowerCase()];
    duty.setAttribute("title", stewardDuties[name.toLowerCase()]);
    duties.append(duty);
  }
  const names = document.createElement("strong");
  names.className = "pet-names";
  names.textContent = detail.who.join(" + ");
  const note = document.createElement("span");
  note.className = "pet-purpose";
  note.textContent = detail.message;
  const caveat = document.createElement("small");
  caveat.className = "pet-disclaimer";
  caveat.textContent = "Chibi-style concept familiars · final art pending";
  dock.append(crew, careTitle, names, duties, note, caveat);
}

for (const [name, role, color] of nodes) {
  const card = document.createElement("article");
  card.className = "card node-card";
  card.style.setProperty("--node-accent", color);
  const wrap = document.createElement("div");
  wrap.className = "node";
  const petFigure = document.createElement("div");
  petFigure.className = "pet-figure";
  petFigure.append(makePet(name));
  const words = document.createElement("div");
  const title = document.createElement("strong");
  title.textContent = name;
  const detail = document.createElement("small");
  detail.textContent = role + " · provisional chibi study; compare source panel";
  const responsibility = document.createElement("small");
  responsibility.className = "node-portal-duty";
  responsibility.textContent = "Portal lens · " + stewardDuties[name.toLowerCase()];
  const reference = document.createElement("a");
  const node = name.toLowerCase();
  reference.href = referenceBase + nodePanels[node].split("/").map(encodeURIComponent).join("/");
  reference.target = "_blank";
  reference.rel = "noopener noreferrer";
  reference.textContent = "View character panel";
  reference.className = "pet-reference-link";
  words.append(title, detail, responsibility, reference);
  wrap.append(petFigure, words);
  card.append(wrap);
  document.querySelector("#node-list").append(card);
}

let token = "";
let registered = false;
const feedback = document.querySelector("#game-feedback");
const results = document.querySelector("#game-results");
const browse = document.querySelector("#game-browse");
const find = document.querySelector("#game-find");
const pathInput = document.querySelector("#game-folder-input");
const quickLaunch = document.querySelector("#game-launch");
const homeGameAction = document.querySelector("#home-game-action");
const homeGameStatus = document.querySelector("#home-game-status");

function notice(message, isError = false) {
  feedback.textContent = message;
  feedback.dataset.error = isError ? "true" : "false";
}
async function post(route, payload) {
  const response = await fetch(route, {
    method: "POST",
    headers: {"Content-Type": "application/json", "X-Conflux-Token": token},
    body: JSON.stringify(payload)
  });
  let data;
  try { data = await response.json(); }
  catch { throw Error("The Portal did not return a valid response."); }
  if (!response.ok) throw Error(data.error || "Request failed.");
  return data;
}

async function launchGame(statusNode, button) {
  button.disabled = true;
  try {
    await post("/api/launch", {id: "conflux-game"});
    statusNode.textContent = "Launch requested. Check your game window.";
  } catch (error) {
    statusNode.textContent = "Launch failed: " + error.message;
  } finally { button.disabled = false; }
}

async function refresh() {
  const target = document.querySelector("#app-list");
  try {
    const response = await fetch("/api/status", {cache: "no-store"});
    if (!response.ok) throw Error("status");
    const data = await response.json();
    token = data.launch_token;
    // Show the actual serving checkout; multiple ZIP/clone installations can
    // otherwise look identical while sharing the same localhost URL.
    document.querySelector("#portal-source-path").textContent =
      data.portal_root ? "Portal serving this page: " + data.portal_root :
      "This Portal process is an older build with no checkout identity. Close it and start the updated Git clone.";
    target.replaceChildren();
    browse.disabled = !data.picker_available;
    browse.title = data.picker_available ?
      "Open the Linux desktop folder chooser" :
      "No kdialog or zenity installed. Paste the folder path below instead.";
    document.querySelector("#game-picker-availability").textContent = data.picker_available ?
      "Native Linux folder chooser available. Or paste a path below." :
      "No native picker installed; paste the folder path from your file manager below.";
    for (const app of data.apps) {
      const card = document.createElement("article");
      card.className = "card app-card";
      card.dataset.app = app.id;
      const title = document.createElement("h3");
      title.textContent = app.name;
      const status = document.createElement("p");
      const isGame = app.id === "conflux-game";
      status.textContent = isGame ?
        (app.action === "launch" ? "Linked to an executable on this computer" :
        "Linux game release available") :
        "Included with this Portal · no download needed";
      if (isGame) registered = app.action === "launch";
      if (app.action === "open") {
        const link = document.createElement("a");
        link.href = app.open_url;
        link.className = "action";
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        link.textContent = "Open";
        card.append(title, status, link);
      } else if (app.action === "download") {
        const link = document.createElement("a");
        link.className = "action";
        link.href = "/downloads";
        link.textContent = "Download";
        card.append(title, status, link);
      } else if (app.action === "launch") {
        const button = document.createElement("button");
        button.className = "action";
        button.textContent = "Launch";
        button.addEventListener("click", () => launchGame(status, button));
        card.append(title, status, button);
      } else {
        const button = document.createElement("button");
        button.className = "action";
        button.disabled = true;
        button.textContent = "Coming Soon";
        card.append(title, status, button);
      }
      target.append(card);
    }
    const gameStatus = document.querySelector("#game-linked-state");
    gameStatus.textContent = registered ?
      "Game folder linked. You can launch it here or in Applications." :
      "Game not linked yet. You can download V0.2 or locate an extracted copy below.";
    quickLaunch.hidden = !registered;
    homeGameAction.textContent = registered ? "Launch Game" : "Get the Game";
    homeGameStatus.textContent = registered ?
      "Your extracted game is linked on this computer and ready to launch." :
      "The playable Linux game is separate from Portal. Download or link it when you want to play.";
  } catch {
    target.textContent = "The local Portal service is unavailable. Restart Python.";
    notice("Could not read local app status.", true);
  }
}
function renderCandidates(data) {
  results.replaceChildren();
  if (data.cancelled) {
    notice("Folder selection cancelled; nothing changed.");
    return;
  }
  if (data.directory) pathInput.value = data.directory;
  const candidates = data.candidates || [];
  if (!candidates.length) {
    notice("No PlayConflux.sh found here. A Git repository clone alone is not the packaged game. Extract the V0.2 Linux release and choose that folder.", true);
    return;
  }
  notice(candidates.length + " possible game launcher(s) found. Confirm the correct path below; nothing has started.");
  for (const item of candidates) {
    const card = document.createElement("article");
    card.className = "candidate card";
    const name = document.createElement("code");
    name.textContent = item.path;
    const description = document.createElement("p");
    description.textContent = item.ready ?
      "Executable found · confirm to link it" :
      "Found, but not executable. Check the extracted game permissions.";
    const button = document.createElement("button");
    button.className = "action";
    button.textContent = "Use this game";
    button.disabled = !item.ready;
    button.addEventListener("click", async () => {
      button.disabled = true;
      try {
        await post("/api/game/register", {path: item.path});
        notice("Game successfully linked. Use Launch to start it.");
        results.replaceChildren();
        await refresh();
      } catch (error) {
        notice("Could not link game: " + error.message, true);
        button.disabled = false;
      }
    });
    card.append(name, description, button);
    results.append(card);
  }
  if (data.truncated) {
    const p = document.createElement("p");
    p.textContent = "Search limit reached; choose a more specific game folder if needed.";
    results.append(p);
  }
}
async function locate(route, body) {
  browse.disabled = true;
  find.disabled = true;
  notice(route === "/api/game/browse" ?
    "Choose the extracted game folder in the desktop dialog." :
    "Searching only the folder you specified...");
  results.replaceChildren();
  try {
    renderCandidates(await post(route, body));
  } catch (error) {
    notice(error.message, true);
  } finally {
    find.disabled = false;
    // Reload picker capability, app statuses and token after the request.
    await refresh();
  }
}

browse.addEventListener("click", () => locate("/api/game/browse", {}));
find.addEventListener("click", () => {
  if (!pathInput.value.trim()) return notice("Choose or enter a folder first.", true);
  locate("/api/game/find", {directory: pathInput.value.trim()});
});
pathInput.addEventListener("keydown", event => {
  if (event.key === "Enter") { event.preventDefault(); find.click(); }
});
quickLaunch.addEventListener("click", () => launchGame(feedback, quickLaunch));
homeGameAction.addEventListener("click", () => {
  if (registered) void launchGame(homeGameStatus, homeGameAction);
  else show("downloads");
});

// Updates are opt-in: no network check or source mutation occurs at startup.
const updatesCheck = document.querySelector("#updates-check");
const updatesApply = document.querySelector("#updates-apply");
const updatesRelaunch = document.querySelector("#updates-relaunch");
const updatesStatus = document.querySelector("#updates-status");
const updatesDetails = document.querySelector("#updates-details");
const localUpdates = window.location.hostname === "127.0.0.1";
let remoteUpdateToken = "";
async function updatePost(route) {
  if (localUpdates) return post(route, {});
  if (!remoteUpdateToken) {
    const session = await fetch("/api/updates/session", {cache:"no-store", redirect:"error"});
    const data = await session.json();
    if (!session.ok || !data.update_token) {
      if (data.pairing && pairingPanel && !pairingPanel.hidden) pairingPanel.open = true;
      throw Error(data.error || "Remote Portal updates are not enabled for this browser.");
    }
    if (data.can_pair && pairingIssuer) pairingIssuer.hidden = false;
    remoteUpdateToken = data.update_token;
  }
  const response = await fetch(route, {method:"POST", redirect:"error",
    headers:{"Content-Type":"application/json", "X-Conflux-Update-Token":remoteUpdateToken},
    body:"{}"
  });
  const data = await response.json();
  if (!response.ok) {
    if (response.status === 403) remoteUpdateToken = "";
    throw Error(data.error || "Portal update request declined.");
  }
  return data;
}
const pairingPanel = document.getElementById?.("tailscale-pair-browser");
const pairingIssuer = document.getElementById?.("tailscale-pair-issuer");
if (pairingPanel && pairingIssuer) {
  pairingPanel.hidden = localUpdates || window.location.protocol !== "https:" ||
    !window.location.hostname.endsWith(".ts.net");
  pairingIssuer.hidden = !localUpdates;
  const code = document.getElementById("tailscale-pair-code");
  const pair = document.getElementById("tailscale-pair-apply");
  const pairStatus = document.getElementById("tailscale-pair-status");
  pair.addEventListener("click", async () => {
    const value = code.value.trim();
    if (!value) { pairStatus.textContent = "Paste the one-time approval code."; return; }
    code.value = "";
    pair.disabled = true;
    try {
      const response = await fetch("/api/updates/pair", {
        method:"POST", redirect:"error", headers:{"Content-Type":"application/json"},
        body:JSON.stringify({code:value})
      });
      const data = await response.json();
      if (!response.ok || !data.paired) throw Error(data.error || "Browser approval failed.");
      remoteUpdateToken = "";
      pairStatus.textContent = "Browser approved. Use Check for Updates above.";
      updateNotice("Browser approved. Use Check for Updates.");
    } catch (error) { pairStatus.textContent = error.message; }
    finally { pair.disabled = false; }
  });
  const create = document.getElementById("tailscale-pair-create");
  const revoke = document.getElementById("tailscale-pair-revoke");
  const output = document.getElementById("tailscale-pair-output");
  const issuerStatus = document.getElementById("tailscale-pair-issuer-status");
  async function managePairing(path) {
    create.disabled = revoke.disabled = true;
    output.hidden = true;
    output.value = "";
    try {
      const data = await updatePost(path);
      if (data.code) {
        output.value = data.code;
        output.hidden = false;
        output.select();
        issuerStatus.textContent = "Copy this code into Pair this browser. It expires in 10 minutes.";
      } else {
        issuerStatus.textContent = "Paired browser approval revoked.";
      }
    } catch (error) { issuerStatus.textContent = error.message; }
    finally { create.disabled = revoke.disabled = false; }
  }
  create.addEventListener("click", () => managePairing("/api/updates/pair/code"));
  revoke.addEventListener("click", () => managePairing("/api/updates/pair/revoke"));
}
const remoteSetup = document.querySelector("#tailscale-update-setup");
const remoteLogin = document.querySelector("#tailscale-update-login");
const remoteSave = document.querySelector("#tailscale-update-save");
const remoteDisable = document.querySelector("#tailscale-update-disable");
const remoteStatus = document.querySelector("#tailscale-update-status");
if (localUpdates && remoteSetup && remoteLogin && remoteSave && remoteDisable && remoteStatus) {
  remoteSetup.hidden = false;
  remoteSetup.addEventListener("toggle", async () => {
    if (!remoteSetup.open) return;
    try {
      const response = await fetch("/api/updates/session", {cache:"no-store"});
      if (!response.ok) return;
      remoteLogin.value = (await response.json()).login || "";
      remoteStatus.textContent = remoteLogin.value ? "Remote Portal updates are enabled for this login." : "Remote Portal updates are off.";
    } catch {}
  });
  async function saveRemoteUpdateOwner(login) {
    remoteSave.disabled = remoteDisable.disabled = true;
    try {
      const data = await post("/api/updates/owner", {login});
      remoteLogin.value = data.enabled ? login : "";
      remoteStatus.textContent = data.enabled
        ? "Enabled. On another device, use Updates & Setup at this Portal's private Tailscale address."
        : "Remote Portal updates are off.";
    } catch (error) { remoteStatus.textContent = error.message; }
    finally { remoteSave.disabled = remoteDisable.disabled = false; }
  }
  remoteSave.addEventListener("click", () => {
    const login = remoteLogin.value.trim();
    if (!login) {
      remoteStatus.textContent = "Enter the account email shown in Tailscale.";
      return;
    }
    void saveRemoteUpdateOwner(login);
  });
  remoteDisable.addEventListener("click", () => saveRemoteUpdateOwner(""));
}
const desktopInstall = document.querySelector("#desktop-install");
const desktopStatus = document.querySelector("#desktop-status");
const desktopExport = document.querySelector("#desktop-export");
if (desktopExport) {
  if (window.location.hostname !== "127.0.0.1") desktopExport.disabled = true;
  desktopExport.addEventListener("click", async () => {
    if (window.location.hostname !== "127.0.0.1") return;
    desktopExport.disabled = true;
    try {
      const data = await post("/api/desktop/export", {});
      desktopStatus.textContent = "Created " + data.desktop_entry +
        ". Open that folder in Dolphin and drag Conflux Portal.desktop to your desktop. " +
        "If KDE asks whether to trust the launcher, confirm only for this file.";
    } catch (error) {
      desktopStatus.textContent = "Could not create the launcher: " + error.message;
    } finally {
      desktopExport.disabled = false;
    }
  });
}
function updateNotice(message, error = false) {
  updatesStatus.textContent = message;
  updatesStatus.dataset.error = error ? "true" : "false";
}
updatesCheck.addEventListener("click", async () => {
  updatesCheck.disabled = true;
  updatesApply.disabled = true;
  updatesRelaunch.disabled = true;
  updateNotice("Checking the official GitHub main branch…");
  updatesDetails.textContent = "This check reads GitHub; it does not change your working files.";
  try {
    const data = await updatePost("/api/updates/check");
    const summary = "Local main " + data.local + " · Official main " +
      data.remote + " · " + data.commits + " new commit(s).";
    if (data.needs_switch) {
      updateNotice("You're on '" + data.current_branch +
        "'. Update will safely switch to main. " + data.detail);
    } else {
      updateNotice(data.detail);
    }
    updatesDetails.textContent = summary + " Changed tracked files: " +
      data.changed_files + ". Local notes are never reset or stashed.";
    updatesApply.disabled = !data.can_apply;
  } catch (error) {
    updateNotice("Could not check: " + error.message, true);
    updatesDetails.textContent = "Nothing has been changed in your working files.";
  } finally {
    updatesCheck.disabled = false;
  }
});
updatesApply.addEventListener("click", async () => {
  updatesApply.disabled = true;
  updatesCheck.disabled = true;
  updateNotice("Applying the checked, fast-forward-only update. Please wait…");
  try {
    const data = await updatePost("/api/updates/apply");
    updateNotice(data.detail + (data.relaunch ? " Relaunch the Portal to finish." : ""));
    updatesDetails.textContent = "Now on official main commit " + data.commit +
      ". No reset, force, stash, clean, or rebase was run.";
    updatesRelaunch.disabled = !data.relaunch;
  } catch (error) {
    updateNotice("Update stopped safely: " + error.message, true);
    updatesDetails.textContent =
      "Your work has not been forcibly overwritten. Check again after resolving the issue.";
  } finally {
    updatesCheck.disabled = false;
  }
});
updatesRelaunch.addEventListener("click", async () => {
  updatesRelaunch.disabled = true;
  updatesCheck.disabled = true;
  updateNotice("Restarting Conflux Portal…");
  const oldToken = localUpdates ? token : remoteUpdateToken;
  try {
    await updatePost("/api/updates/relaunch");
    let reconnected = false;
    for (let attempt = 0; attempt < 55; attempt++) {
      await new Promise(resolve => setTimeout(resolve, 450));
      try {
        const response = await fetch(localUpdates ? "/api/status" : "/api/updates/session", {cache:"no-store"});
        if (response.ok) {
          const data = await response.json();
          const nextToken = localUpdates ? data.launch_token : data.update_token;
          if (nextToken && nextToken !== oldToken) {
            reconnected = true;
            break;
          }
        }
      } catch { /* Expected while the server relinquishes its listening port. */ }
    }
    if (reconnected) {
      window.location.reload();
      return;
    }
    updateNotice("The restart is taking longer than expected. Try refreshing this page.", true);
  } catch (error) {
    updateNotice("Could not relaunch: " + error.message, true);
  }
  updatesRelaunch.disabled = false;
  updatesCheck.disabled = false;
});
desktopInstall.addEventListener("click", async () => {
  desktopInstall.disabled = true;
  desktopStatus.textContent = "Adding Conflux Portal to your Linux Applications menu…";
  try {
    const data = await post("/api/desktop/install", {});
    desktopStatus.textContent = "Added successfully! Search for 'Conflux Portal' in your Linux Applications menu. " +
      "This shortcut launches only your current local Portal.";
  } catch (error) {
    desktopStatus.textContent = "Could not add the shortcut: " + error.message;
  } finally {
    desktopInstall.disabled = false;
  }
});

// A direct visit to /downloads must show the download page, not the home menu.
show(window.location.pathname === "/downloads" ? "downloads" : "home");
refresh();
