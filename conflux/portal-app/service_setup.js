"use strict";

// Links are separate from installation and registration. A remote browser's
// loopback is not the media host, and a local Serve config is not proof that a
// named route is approved. Reuse the directory on the current private origin.
async function showPortalMediaDirectory() {
  const local = document.getElementById("media-service-local");
  const remote = document.getElementById("media-service-remote");
  const status = document.getElementById("media-service-directory-status");
  const link = document.getElementById("media-service-private-link");
  if (!local || !remote || !status || !link) return;
  link.hidden = true;
  const location = window.location;
  remote.hidden = false;
  if (location.hostname === "127.0.0.1") {
    local.hidden = false;
    status.textContent = "Looking for the configured private Tailscale directory…";
    try {
      const response = await fetch("/api/services/directory", {cache:"no-store"});
      const directory = response.ok && (await response.json()).url;
      if (typeof directory === "string") {
        const url = new URL(directory);
        if (url.protocol === "https:" && url.hostname.endsWith(".ts.net") &&
            !url.username && !url.password && !url.search && !url.hash &&
            ["/media-services", "/media-services/"].includes(url.pathname)) {
          link.href = url.href;
          link.hidden = false;
          status.textContent = "Open the saved private links on Tailscale. The media host and service must be online.";
          return;
        }
      }
    } catch {}
    status.textContent = "No private link page is configured for this Portal. Use the Tailscale dashboard or the local fallback below.";
    return;
  }
  status.textContent = "Open the Portal on the media host for local links, or use Tailscale for approved remote services.";
  if (location.protocol !== "https:" || !location.hostname.endsWith(".ts.net")) return;
  try {
    const response = await fetch("/media-services", {
      credentials:"omit", redirect:"error", cache:"no-store"
    });
    if (response.ok && response.headers.get("content-type")?.startsWith("text/html") &&
        /<title>Conflux Portal [|] Media Services<\/title>/i.test(await response.text())) {
      link.hidden = false;
      status.textContent = "Open the saved private links for this Portal. The media host and service must be online.";
      return;
    }
  } catch {}
  status.textContent = "This Portal doesn't have a private link page. Find approved services in the Tailscale dashboard.";
}
document.querySelectorAll('[data-page="service-setup"], [data-go="service-setup"]').forEach(control => {
  control.addEventListener("click", showPortalMediaDirectory, {once:true});
});
function appendPortalSetupCommand(parent, command) {
  const pre = document.createElement("pre"), code = document.createElement("code");
  code.textContent = command; pre.append(code); parent.append(pre);
  const copy = document.createElement("button");
  copy.type = "button"; copy.className = "action secondary"; copy.textContent = "Copy command";
  copy.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(command);
      copy.textContent = "Copied";
    } catch {
      copy.textContent = "Select and copy the command above";
    }
  });
  parent.append(copy);
}
// Installation controls are only available from the desktop's loopback Portal.
(() => {
  const byId = id => document.getElementById(id);
  const check = byId("mirror-check"), install = byId("mirror-install");
  const approve = byId("mirror-approve"), status = byId("mirror-status");
  const output = byId("mirror-report");
  if (!check || !install || !approve || !status || !output) return;
  let token = "";
  const local = window.location.hostname === "127.0.0.1";
  const message = txt => { status.textContent = txt; };
  function reset() { token = ""; approve.checked = false; install.disabled = true; }
  function add(node, tag, value) {
    const el = document.createElement(tag);
    el.textContent = String(value);
    node.append(el);
    return el;
  }
  async function call(route, body) {
    const response = await fetch("/api/status", {cache:"no-store"});
    if (!response.ok) throw Error("Portal session unavailable");
    const session = await response.json();
    const result = await fetch(route, {
      method:"POST",
      headers:{"Content-Type":"application/json", "X-Conflux-Token":session.launch_token},
      body:JSON.stringify(body)
    });
    const payload = await result.json();
    if (!result.ok) throw Error(payload.error || "Request declined");
    return payload;
  }
  function render(data) {
    output.replaceChildren();
    add(output, "h3", "Media service requirements");
    add(output, "p", "Host: " + data.host);
    const checks = add(output, "ul", "");
    for (const [key,value] of Object.entries(data.checks || {}))
      add(checks, "li", key.replaceAll("_", " ") + ": " + (value ? "ready" : "needs attention"));
    const deps = data.dependency_plan;
    if (!data.platform) {
      add(output, "p", "This installer supports Bazzite and CachyOS.");
    } else if (deps && deps.suggested_install_command_NOT_EXECUTED) {
      add(output, "p", "Missing CachyOS packages: " + deps.missing_required_packages.join(", "));
      add(output, "p", "Review and run this in Konsole on this computer, then check again. Pacman may also update installed packages. Portal won’t run it for you.");
      appendPortalSetupCommand(output, deps.suggested_install_command_NOT_EXECUTED);
    }
    if (data.platform === "cachyos" && data.checks.podman && !data.checks.user_quadlet) {
      add(output, "p", "Podman is installed, but its user Quadlet generator isn’t available. Check the Podman package before installing services.");
    }
    const ports = add(output, "ul", "");
    for (const [name,service] of Object.entries(data.services || {}))
      add(ports, "li", name + ": " + service.local_url +
          " (optional Tailscale HTTPS port " + service.optional_tailscale_https_port + ")" +
          (!service.port_free ? " — port occupied" : "") +
          (service.unit_conflict || service.state_conflict ? " — files already exist" : ""));
    add(output, "p", data.ready ? "New installation is available for approval." :
        "Installation is blocked. No packages or services have been changed.");
  }
  if (!local) {
    check.disabled = true; reset();
    message("View-only over Tailscale. Open http://127.0.0.1:8765 on the computer hosting the services to install.");
    return;
  }
  check.addEventListener("click", async () => {
    reset(); check.disabled = true;
    message("Checking prerequisites and local ports without making changes…");
    try {
      const data = await call("/api/services/check", {});
      render(data);
      token = data.ready ? (data.plan_token || "") : "";
      message(token ? "Review the proposed installation, then tick the approval box." :
              "Check blocked installation; see the report above.");
    } catch (error) { message("Check failed: " + error.message); }
    finally { check.disabled = false; }
  });
  approve.addEventListener("change", () => {
    install.disabled = !token || !approve.checked;
  });
  install.addEventListener("click", async () => {
    if (!token || !approve.checked || !local) return;
    const selected = token; reset(); check.disabled = true;
    message("A second confirmation will appear on this computer. Approve it only if you are ready to download and start NEW services.");
    try {
      const result = await call("/api/services/install", {
        plan_token:selected, explicit_confirmation:"INSTALL NEW BAZZITE MIRROR"
      });
      output.replaceChildren();
      add(output, "h3", "Installation result");
      for (const [name,state] of Object.entries(result.services || {}))
        add(output, "p", name + ": " + (state.started ? "started" : "needs review") + " — " + state.url);
      message(result.all_started ? "New empty services started. Complete each app's local first-run setup; backups and Tailscale routes are separate." :
              "Some services need manual review. Existing libraries were not imported or replaced.");
    } catch (error) { message("Stopped: " + error.message + " Run a fresh check before trying again."); }
    finally { check.disabled = false; }
  });
})();

/* Existing service media storage updater. Independent of the new installer:
 * a Git update never touches user Quadlets, and this section requires its own
 * explicit preview, checkbox and native confirmation. */
(() => {
  const get = id => document.getElementById(id);
  const service = get("mirror-storage-service"), target = get("mirror-storage-target");
  const folder = get("mirror-storage-folder"), browse = get("mirror-storage-browse");
  const preview = get("mirror-storage-preview"), review = get("mirror-storage-plan");
  const approve = get("mirror-storage-approve"), apply = get("mirror-storage-apply");
  const status = get("mirror-storage-status");
  if (![service,target,folder,browse,preview,review,approve,apply,status].every(Boolean)) return;
  const local = window.location.hostname === "127.0.0.1";
  const choices = {
    jellyfin: [["/media","/media · videos"]],
    kavita: [["/books","/books · books"],["/comics","/comics · comics"],
             ["/manga","/manga · manga"]],
    navidrome: [["/music","/music · music"]]
  };
  let planToken = "";
  const say = message => { status.textContent = message; };
  const row = (parent, tag, message) => {
    const el = document.createElement(tag);
    el.textContent = String(message);
    parent.append(el);
    return el;
  };
  const reset = () => {
    planToken = "";
    approve.checked = false;
    apply.disabled = true;
    preview.replaceChildren();
  };
  const updateDestinations = () => {
    target.replaceChildren();
    for (const [value,label] of choices[service.value] || []) {
      const opt = document.createElement("option");
      opt.value = value;
      opt.textContent = label;
      target.append(opt);
    }
    reset();
  };
  async function request(route, payload) {
    const r = await fetch("/api/status", {cache:"no-store"});
    if (!r.ok) throw Error("Portal session unavailable");
    const token = (await r.json()).launch_token;
    const result = await fetch(route, {
      method:"POST",
      headers:{"Content-Type":"application/json","X-Conflux-Token":token},
      body:JSON.stringify(payload)
    });
    const data = await result.json();
    if (!result.ok) throw Error(data.error || "Storage action declined");
    return data;
  }
  service.addEventListener("change", updateDestinations);
  target.addEventListener("change", reset);
  folder.addEventListener("input", reset);
  updateDestinations();
  if (!local) {
    for (const control of [service,target,folder,browse,review,approve,apply]) {
      control.disabled = true;
    }
    say("Storage changes are available only at http://127.0.0.1:8765 on the computer hosting the services.");
    return;
  }
  browse.addEventListener("click", async () => {
    reset();
    browse.disabled = true;
    say("Choose a directory in the native folder picker...");
    try {
      const data = await request("/api/services/storage/browse", {});
      if (!data.cancelled && data.folder) {
        folder.value = data.folder;
        say("Folder selected. Preview it to verify that the external drive is mounted.");
      } else {
        say(data.detail || "No folder selected. You can paste its absolute path from Dolphin.");
      }
    } catch (err) {
      say("Folder selection failed: " + err.message);
    } finally { browse.disabled = false; }
  });
  review.addEventListener("click", async () => {
    reset();
    if (!folder.value.trim()) { say("Choose or enter a mounted media folder first."); return; }
    review.disabled = true;
    say("Inspecting the existing Quadlet, source filesystem, and proposed mount line...");
    try {
      const data = await request("/api/services/storage/plan", {
        service:service.value, destination:target.value, host_folder:folder.value.trim()
      });
      row(preview, "h3", "Proposed update for " + data.service);
      row(preview, "p", "Current media source: " + data.current_host_folder);
      row(preview, "p", "New media source: " + data.new_host_folder);
      row(preview, "p", "Mounted at: " + data.mount.mount_point +
          " (" + data.mount.filesystem + ")");
      row(preview, "p", "Will write: " + data.preview);
      row(preview, "p", "Existing account, cache, databases, and other Quadlet settings stay in place.");
      row(preview, "p", "A backup of the old Quadlet is saved before updating. If running, only this service is restarted.");
      planToken = data.will_change ? (data.plan_token || "") : "";
      say(data.will_change ? "Review the proposal, then approve the selected-service change below." :
          "This media source is already configured. Nothing needs changing.");
    } catch (err) { say("Preview blocked: " + err.message); }
    finally { review.disabled = false; }
  });
  approve.addEventListener("change", () => {
    apply.disabled = !planToken || !approve.checked;
  });
  apply.addEventListener("click", async () => {
    if (!planToken || !approve.checked) return;
    const selected = planToken;
    reset();
    review.disabled = true;
    say("Confirm this exact mount change in the native desktop dialog.");
    try {
      const result = await request("/api/services/storage/apply", {
        plan_token:selected, explicit_confirmation:"APPLY READ-ONLY MEDIA MOUNT"
      });
      row(preview, "h3", "Mount update applied");
      row(preview, "p", result.service + ": " + result.host_folder +
          " → " + result.destination);
      row(preview, "p", "Original Quadlet backup: " + result.unit_backup);
      row(preview, "p", result.restarted ?
          "The selected service was restarted; check the library in its browser UI." :
          "The service was stopped and remains stopped. Its updated mount will be used at next start.");
      say("Configuration updated without reinstalling the app or moving media. Test a sample file.");
    } catch (err) {
      say("Update stopped: " + err.message + " Check logs and try a fresh preview.");
    } finally { review.disabled = false; }
  });
})();

/* Optional add-ons and named service advertisements are distinct, opt-in actions. */
(() => {
  const get = id => document.getElementById(id);
  const addon = ["app", "check", "report", "approve", "install", "status"].map(k => get("addon-" + k));
  const named = ["app", "check", "report", "ready", "apply", "status"].map(k => get("named-service-" + k));
  const local = window.location.hostname === "127.0.0.1";
  function row(parent, tag, value) {
    const el = document.createElement(tag);
    el.textContent = String(value);
    parent.append(el);
    return el;
  }
  function notice(el, text) { el.textContent = text; }
  async function call(route, body) {
    const session = await fetch("/api/status", {cache:"no-store"});
    if (!session.ok) throw Error("Local Portal session unavailable.");
    const data = await session.json();
    const resp = await fetch("/api/services/" + route, {
      method:"POST", headers:{"Content-Type":"application/json", "X-Conflux-Token":data.launch_token},
      body:JSON.stringify(body),
    });
    const info = await resp.json();
    if (!resp.ok) throw Error(info.error || "Request declined.");
    return info;
  }
  function details(out, data) {
    out.replaceChildren();
    if (data.host) row(out, "p", "Host: " + data.host);
    if (data.local_url) row(out, "p", "Local app: " + data.local_url);
    for (const [name, service] of Object.entries(data.services || {})) {
      const url = service.local_url || service.url;
      if (url) row(out, "p", name + ": " + url);
    }
    if (data.service) row(out, "p", "Named service: " + data.service);
    if (data.release) row(out, "p", "Release: " + data.release);
    for (const key of ["detail", "requirements", "guidance", "warning"]) {
      for (const value of [].concat(data[key] || [])) row(out, "p", value);
    }
    if (data.checks) {
      const list = row(out, "ul", "");
      for (const [key, value] of Object.entries(data.checks))
        row(list, "li", key.replaceAll("_"," ") + ": " + (value ? "ready" : "needs attention"));
    }
    for (const item of data.setup_commands || []) {
      row(out, "p", item.label);
      appendPortalSetupCommand(out, item.command);
    }
    if (data.command) {
      row(out, "p", "Manual fallback if Portal cannot run Tailscale:");
      appendPortalSetupCommand(out, data.command);
    }
  }
  if (addon.every(Boolean)) {
    const [select, check, out, approve, apply, status] = addon;
    let plan = "";
    const reset = () => { plan = ""; approve.checked = false; apply.disabled = true; };
    reset();
    check.disabled = !local;
    if (!local) notice(status, "Open Portal at 127.0.0.1 on the host to use setup.");
    select.addEventListener("change", () => { reset(); out.replaceChildren(); notice(status, ""); });
    approve.addEventListener("change", () => { apply.disabled = !plan || !approve.checked; });
    check.addEventListener("click", async () => {
      if (!local) return;
      reset();
      check.disabled = select.disabled = true;
      notice(status, "Checking prerequisites without making changes…");
      try {
        const data = await call("addon/check", {app:select.value});
        details(out, data);
        plan = data.ready ? (data.plan_token || "") : "";
        notice(status, plan ? "Review and approve to install this one app." : "Setup is blocked. See the checklist above.");
      } catch (error) { notice(status, error.message); }
      finally { check.disabled = select.disabled = false; }
    });
    apply.addEventListener("click", async () => {
      if (!local || !plan || !approve.checked) return;
      const token = plan;
      reset();
      check.disabled = select.disabled = true;
      notice(status, "Approve on this computer. Image downloads and startup can take a few minutes.");
      try {
        const data = await call("addon/install", {app:select.value, plan_token:token,
          explicit_confirmation:"INSTALL SELECTED ADD-ON"});
        details(out, data);
        notice(status, data.ready || data.all_started ? "Local setup completed. Open the app locally to finish any first-run steps." : "Local readiness wasn’t verified. Review the result above.");
      } catch (error) { notice(status, error.message); }
      finally { check.disabled = select.disabled = false; }
    });
  }
  if (named.every(Boolean)) {
    const [select, check, out, ready, apply, status] = named;
    const auto = get("named-service-register");
    const connection = get("named-registry-connection");
    const tailnet = get("named-registry-tailnet");
    const client = get("named-registry-client-id");
    const secret = get("named-registry-secret");
    const connect = get("named-registry-connect");
    const disconnect = get("named-registry-disconnect");
    const connectionStatus = get("named-registry-status");
    if (connect && disconnect && tailnet && client && secret && connectionStatus) {
      for (const control of [connect, disconnect, tailnet, client, secret]) control.disabled = !local;
      connect.addEventListener("click", async () => {
        if (!local) return;
        const client_secret = secret.value;
        secret.value = "";
        connect.disabled = disconnect.disabled = true;
        notice(connectionStatus, "Checking the Services credential…");
        try {
          const data = await call("tailscale/connect", {tailnet:tailnet.value, client_id:client.value, client_secret});
          tailnet.value = client.value = "";
          notice(connectionStatus, data.detail);
        } catch (error) { notice(connectionStatus, error.message); }
        finally { connect.disabled = disconnect.disabled = false; }
      });
      disconnect.addEventListener("click", async () => {
        if (!local) return;
        disconnect.disabled = true;
        try {
          const data = await call("tailscale/disconnect", {});
          notice(connectionStatus, data.detail);
        } catch (error) { notice(connectionStatus, error.message); }
        finally { disconnect.disabled = false; }
      });
    }
    let plan = "";
    const reset = () => { plan = ""; apply.disabled = true; };
    reset();
    check.disabled = !local || !ready.checked;
    if (auto) auto.disabled = check.disabled;
    if (!local) notice(status, "Open Portal at 127.0.0.1 on the host to register a service.");
    select.addEventListener("change", () => { reset(); out.replaceChildren(); notice(status, ""); });
    ready.addEventListener("change", () => {
      reset();
      check.disabled = !local || !ready.checked;
      if (auto) auto.disabled = check.disabled;
    });
    if (auto) auto.addEventListener("click", async () => {
      if (!local || !ready.checked) return;
      reset();
      auto.disabled = select.disabled = ready.disabled = check.disabled = true;
      notice(status, "Checking the local app before registering it…");
      try {
        const data = await call("tailscale/check", {app:select.value, setup_complete:true});
        details(out, data);
        if (!data.ready || !data.plan_token) {
          notice(status, "The app or host is not ready. See the reason above.");
          return;
        }
        notice(status, "Confirm on this computer to create the named entry and advertise the host.");
        const result = await call("tailscale/register", {
          plan_token:data.plan_token, setup_complete:true, create_entry:true,
          explicit_confirmation:"REGISTER PRIVATE SERVICE",
        });
        details(out, result);
        if (result.url) row(out, "p", "Tailscale URL: " + result.url);
        notice(status, result.status === "pending_approval" ? "Dashboard entry verified; host approval is pending." :
          result.registered ? "Dashboard entry and local host advertisement verified. Test from another device." :
          "Dashboard entry verified, but the host was not confirmed.");
      } catch (error) {
        notice(status, error.message);
        if (connection && error.message.includes("Connect Tailscale Services")) connection.open = true;
      } finally {
        select.disabled = ready.disabled = false;
        auto.disabled = check.disabled = !ready.checked;
      }
    });
    check.addEventListener("click", async () => {
      if (!local || !ready.checked) return;
      reset();
      check.disabled = select.disabled = ready.disabled = true;
      notice(status, "Checking the local app and named route…");
      try {
        const data = await call("tailscale/check", {app:select.value, setup_complete:true});
        details(out, data);
        plan = data.ready ? (data.plan_token || "") : "";
        apply.disabled = !plan;
        notice(status, plan ? "Review the name and register this host." : "Registration is blocked. See the result above.");
      } catch (error) { notice(status, error.message); }
      finally { select.disabled = ready.disabled = false; check.disabled = !ready.checked; }
    });
    apply.addEventListener("click", async () => {
      if (!local || !plan || !ready.checked) return;
      const token = plan;
      reset();
      check.disabled = select.disabled = ready.disabled = true;
      notice(status, "Confirm on this computer to advertise the named service.");
      try {
        const data = await call("tailscale/register", {plan_token:token, setup_complete:true,
          explicit_confirmation:"REGISTER PRIVATE SERVICE"});
        details(out, data);
        if (data.url) row(out, "p", "Tailscale URL (test from another tailnet device): " + data.url);
        notice(status, data.status === "pending_approval" ?
          "Advertised. Approve this host in the Tailscale Services dashboard." :
          data.registered ? "Local advertisement verified. Check approval and test from another Tailscale device." :
          "Advertisement wasn’t verified. Review the result above.");
      } catch (error) { notice(status, error.message); }
      finally { select.disabled = ready.disabled = false; check.disabled = !ready.checked; }
    });
  }
})();
