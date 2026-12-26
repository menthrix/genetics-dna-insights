"use strict";

const $ = (id) => document.getElementById(id);
const toBytes = (text) => Uint8Array.from(atob(text.replace(/-/g, "+").replace(/_/g, "/") + "=".repeat((4 - text.length % 4) % 4)), (c) => c.charCodeAt(0));
const toText = (buffer) => btoa(String.fromCharCode(...new Uint8Array(buffer))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");

async function post(path, body = {}) {
  const response = await fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body), credentials: "same-origin" });
  const result = await response.json();
  if (!response.ok) throw Error(result.error || "The request failed.");
  return result;
}

function say(text, error = false) {
  $("login-message").textContent = text;
  $("login-message").className = error ? "error" : "";
}

function button(label, action, secondary = false) {
  const node = document.createElement("button");
  node.type = "button";
  node.textContent = label;
  if (secondary) node.className = "secondary";
  node.addEventListener("click", async () => {
    node.disabled = true;
    try { await action(); } catch (error) { say(error.name === "NotAllowedError" ? "Cancelled. Try again when you're ready." : error.message, true); }
    node.disabled = false;
  });
  $("login-actions").append(node);
  return node;
}

async function signIn() {
  const options = await post("/auth/login/options");
  const credential = await navigator.credentials.get({ publicKey: { ...options, challenge: toBytes(options.challenge) } });
  await post("/auth/login/verify", {
    id: credential.id,
    clientDataJSON: toText(credential.response.clientDataJSON),
    authenticatorData: toText(credential.response.authenticatorData),
    signature: toText(credential.response.signature),
  });
  location.assign("/");
}

function deviceName() {
  const agent = navigator.userAgent;
  if (/iPhone/.test(agent)) return "iPhone";
  if (/iPad/.test(agent) || (/Macintosh/.test(agent) && navigator.maxTouchPoints > 1)) return "iPad";
  if (/Macintosh/.test(agent)) return "Mac";
  return "Passkey";
}

async function createPasskey() {
  const name = `${deviceName()}, ${new Date().toLocaleDateString()}`;
  const options = await post("/auth/register/options");
  const publicKey = {
    ...options,
    challenge: toBytes(options.challenge),
    user: { ...options.user, id: toBytes(options.user.id) },
    excludeCredentials: options.excludeCredentials.map((item) => ({ ...item, id: toBytes(item.id) })),
  };
  const credential = await navigator.credentials.create({ publicKey });
  await post("/auth/register/verify", {
    name,
    clientDataJSON: toText(credential.response.clientDataJSON),
    attestationObject: toText(credential.response.attestationObject),
  });
}

async function start() {
  const status = await post("/auth/status");
  if (!status.secure_address || !window.PublicKeyCredential) {
    $("login-title").textContent = "Open the secure address";
    $("login-text").textContent = "This dashboard opens only with a passkey, and passkeys work only on its secure address.";
    if (status.address) {
      const link = document.createElement("a");
      link.href = status.address;
      link.textContent = status.address;
      $("login-text").append(" ", link);
    }
    return;
  }
  if (status.signed_in) {
    $("login-title").textContent = "Passkeys";
    $("login-text").textContent = "You're signed in. Sessions last 12 hours. Passkeys saved in iCloud Keychain sync to your other Apple devices, so one is usually enough.";
    $("manage").hidden = false;
    for (const item of status.passkeys) {
      const row = document.createElement("li");
      row.textContent = `${item.name}: created ${item.created}${item.last_used ? `, last used ${item.last_used}` : ""}`;
      $("passkey-list").append(row);
    }
    button("Back to the dashboard", async () => location.assign("/"));
    if (status.locked) {
      const note = document.createElement("p");
      note.textContent = "Adding passkeys is locked. Only these passkeys can open the dashboard, and no new one can be added from any browser.";
      $("manage").append(note);
    } else {
      button("Add another passkey", async () => {
        await createPasskey();
        location.reload();
      }, true);
    }
    return;
  }
  if (!status.registered) {
    $("login-title").textContent = "Create your passkey";
    if (!status.setup_open) {
      $("login-text").textContent = "No passkey exists yet, and setup is closed. Setup opens from the server for 30 minutes at a time.";
      return;
    }
    $("login-text").textContent = "Your device makes the passkey and keeps it in iCloud Keychain, so it syncs to your other Apple devices. Confirm with Face ID or Touch ID. There's nothing to type.";
    button("Create passkey", async () => {
      await createPasskey();
      location.assign("/");
    });
    return;
  }
  $("login-text").textContent = "Sign in with the passkey saved on this device or in your password manager.";
  button("Sign in with passkey", signIn);
}

start().catch((error) => say(error.message, true));
