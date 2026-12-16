"use strict";

const translations = {
  de: {
    guide: "Spielguide", discover: "Entdecken", submit: "Fund teilen", account: "Mein Konto", admin: "Admin",
    login: "Anmelden", register: "Registrieren", logout: "Abmelden", search: "Suchen", category: "Kategorie",
    allCategories: "Alle Kategorien", waffe: "Waffen", fahrzeug: "Fahrzeuge", event: "NPC-Events",
    back: "← Zurück", username: "Benutzername", password: "Passwort", title: "Titel", location: "Ort",
    description: "Beschreibung", mapImage: "Kartenbild (optional, max. 4 MB)", itemImage: "Fundbild (optional, max. 4 MB)",
    removeMap: "Kartenbild entfernen", removeItem: "Fundbild entfernen", spoilerEntry: "Kann Spoiler enthalten",
    showAuthor: "Meinen Benutzernamen veröffentlichen", select: "Bitte auswählen", save: "Speichern",
    myEntries: "Meine Einreichungen", settings: "Einstellungen", currentPassword: "Aktuelles Passwort",
    newPassword: "Neues Passwort (optional, mindestens 12 Zeichen)", backup: "Backup herunterladen",
    allEntries: "Alle Einträge", users: "Nutzer", disclaimer: "Inoffiziell · Nicht mit Rockstar Games verbunden.",
    credentialHint: "Name: 3–30 Buchstaben, Zahlen, Punkt, Unterstrich oder Bindestrich. Passwort: 12–256 Zeichen.",
    submissionHint: "Neue Funde werden vor der Veröffentlichung geprüft. Bilder: PNG, JPEG oder WebP; insgesamt maximal 10 MB.",
    guardOn: "Spoilerschutz: AN", guardOff: "Spoilerschutz: AUS", protected: "Spoiler-geschützter Fund",
    warning: "Dieser Fund kann Spielinhalte, Orte oder Begegnungen verraten.", reveal: "Fund anzeigen",
    empty: "Keine Einträge gefunden.", view: "Ansehen", pending: "In Prüfung", approved: "Veröffentlicht",
    rejected: "Abgelehnt", author: "Von", note: "Prüfhinweis", approve: "Freigeben", reject: "Ablehnen",
    defer: "Zurückstellen", delete: "Löschen", edit: "Bearbeiten", editTitle: "Fund bearbeiten",
    deleteConfirm: "Wirklich endgültig löschen?", deleteUserConfirm: "Konto löschen? Seine Einträge bleiben anonym erhalten.",
    deleteUser: "Konto löschen", success: "Gespeichert.", registered: "Konto erstellt. Bitte anmelden.",
    submitted: "Fund eingereicht und wartet auf Prüfung.", loggedOut: "Abgemeldet.",
    serverMissing: "Community-Server nicht erreichbar oder nicht korrekt konfiguriert.",
    login_required: "Bitte melde dich erneut an.", forbidden: "Keine Berechtigung.", not_found: "Nicht gefunden.",
    invalid_input: "Ungültige Eingabe.", invalid_credentials: "Ungültiger Benutzername oder ungültiges Passwort.",
    invalid_login: "Benutzername oder Passwort ist falsch.", username_taken: "Dieser Benutzername ist bereits vergeben.",
    invalid_entry: "Bitte alle Felder innerhalb der angegebenen Grenzen ausfüllen.",
    invalid_image: "Ungültiges Bild: nur PNG, JPEG oder WebP bis 4 MB.", too_large: "Anfrage zu groß (maximal 10 MB).",
    confirmation_required: "Bitte zuerst die Spoilerwarnung bestätigen.", request_failed: "Die Anfrage ist fehlgeschlagen.",
    origin_not_allowed: "Diese Frontend-Adresse ist auf dem Server nicht freigegeben.",
    rate_limited: "Zu viele Anmelde- oder Registrierungsversuche. Bitte warte kurz.",
    previous: "← Zurück", next: "Weiter →", results: "Ergebnisse", page: "Seite", preview: "Vorschau umschalten",
    draftRestored: "Dein lokaler Entwurf wurde wiederhergestellt. Bilder müssen erneut ausgewählt werden.",
    researchTitle: "Recherche und KI-Entwurf", researchHint: "Sucht im Web und erstellt mit dem lokal konfigurierten Modell einen Entwurf. Quellen und Aussagen müssen geprüft werden; veröffentlicht wird nichts automatisch.",
    researchQuery: "Suchbegriffe", generate: "Entwurf erstellen",
    generated: "Entwurf erstellt. Prüfe Quellen und Angaben, ergänze fehlende Felder und reiche ihn zur Prüfung ein.",
    research_not_configured: "Websuche oder lokales KI-Modell sind auf dem Server nicht eingerichtet.",
    research_no_sources: "Keine verwendbaren Quellen gefunden. Versuche andere Suchbegriffe.",
    research_failed: "Recherche oder KI-Erstellung fehlgeschlagen. Serverprotokoll und Konfiguration prüfen.",
    replaceDraft: "Den bestehenden lokalen Entwurf durch den KI-Entwurf ersetzen?",
  },
  en: {
    guide: "Game guide", discover: "Discover", submit: "Share a discovery", account: "My account", admin: "Admin",
    login: "Sign in", register: "Register", logout: "Sign out", search: "Search", category: "Category",
    allCategories: "All categories", waffe: "Weapons", fahrzeug: "Vehicles", event: "NPC events",
    back: "← Back", username: "Username", password: "Password", title: "Title", location: "Location",
    description: "Description", mapImage: "Map image (optional, max 4 MB)", itemImage: "Discovery image (optional, max 4 MB)",
    removeMap: "Remove map image", removeItem: "Remove discovery image", spoilerEntry: "May contain spoilers",
    showAuthor: "Publish my username", select: "Please select", save: "Save",
    myEntries: "My submissions", settings: "Settings", currentPassword: "Current password",
    newPassword: "New password (optional, at least 12 characters)", backup: "Download backup",
    allEntries: "All entries", users: "Users", disclaimer: "Unofficial · Not affiliated with Rockstar Games.",
    credentialHint: "Name: 3–30 letters, numbers, dots, underscores or hyphens. Password: 12–256 characters.",
    submissionHint: "New discoveries are reviewed before publication. Images: PNG, JPEG or WebP; 10 MB total maximum.",
    guardOn: "Spoiler protection: ON", guardOff: "Spoiler protection: OFF", protected: "Spoiler-protected discovery",
    warning: "This discovery may reveal game content, locations or encounters.", reveal: "Show discovery",
    empty: "No entries found.", view: "View", pending: "Under review", approved: "Published",
    rejected: "Rejected", author: "By", note: "Review note", approve: "Approve", reject: "Reject",
    defer: "Return to review", delete: "Delete", edit: "Edit", editTitle: "Edit discovery",
    deleteConfirm: "Permanently delete this entry?", deleteUserConfirm: "Delete account? Its entries will remain anonymous.",
    deleteUser: "Delete account", success: "Saved.", registered: "Account created. Please sign in.",
    submitted: "Discovery submitted for review.", loggedOut: "Signed out.",
    serverMissing: "Community server unavailable or not configured correctly.",
    login_required: "Please sign in again.", forbidden: "Access denied.", not_found: "Not found.",
    invalid_input: "Invalid input.", invalid_credentials: "Invalid username or password.",
    invalid_login: "Incorrect username or password.", username_taken: "This username is already taken.",
    invalid_entry: "Please fill in all fields within the stated limits.",
    invalid_image: "Invalid image: PNG, JPEG or WebP up to 4 MB only.", too_large: "Request too large (10 MB maximum).",
    confirmation_required: "Please confirm the spoiler warning first.", request_failed: "The request failed.",
    origin_not_allowed: "This frontend origin is not allowed by the server.",
    rate_limited: "Too many sign-in or registration attempts. Please wait a moment.",
    previous: "← Previous", next: "Next →", results: "results", page: "Page", preview: "Toggle preview",
    draftRestored: "Your local draft was restored. Select images again.",
    researchTitle: "Research and AI draft", researchHint: "Search the web and create a draft with the locally configured model. Check sources and claims; nothing is published automatically.",
    researchQuery: "Search terms", generate: "Create draft",
    generated: "Draft created. Check sources and claims, complete missing fields, and submit it for review.",
    research_not_configured: "Web search or the local AI model is not configured on the server.",
    research_no_sources: "No usable sources found. Try different search terms.",
    research_failed: "Research or AI generation failed. Check the server logs and configuration.",
    replaceDraft: "Replace your existing local draft with the AI draft?",
  },
};

let language = localStorage.getItem("vc-language") === "de" ? "de" : "en";
let guard = localStorage.getItem("vc-spoiler-guard") !== "off";
let token = localStorage.getItem("vc-token") || "";
let user = null;
let backend = null;
let currentView = "discover";
let selectedId = null;
let selectedRevealed = false;
let editingId = null;
let imageUrls = [];
let page = 1;
let total = 0;
const scopePages = {own: 1, all: 1};
const pageSize = 12;

const t = (key) => translations[language][key] || translations[language].request_failed;
const $ = (selector) => document.querySelector(selector);

function message(key) {
  const box = $("#message");
  box.textContent = t(key);
  box.hidden = false;
}

function clearMessage() {
  $("#message").hidden = true;
}

function translate() {
  document.documentElement.lang = language;
  document.querySelectorAll("[data-i18n]").forEach((element) => { element.textContent = t(element.dataset.i18n); });
  $("#language").textContent = language === "de" ? "EN" : "DE";
  $("#language").dataset.targetLanguage = language === "de" ? "en" : "de";
  $("#language").setAttribute("aria-label", language === "de" ? "Switch to English" : "Auf Deutsch wechseln");
  $("#spoiler-toggle").textContent = t(guard ? "guardOn" : "guardOff");
  $("#spoiler-toggle").setAttribute("aria-pressed", String(guard));
  document.querySelectorAll("[data-auth]").forEach((el) => { el.hidden = !user; });
  document.querySelectorAll("[data-guest]").forEach((el) => { el.hidden = !!user; });
  document.querySelectorAll("[data-admin]").forEach((el) => { el.hidden = !user?.is_admin; });
  document.querySelectorAll("[data-edit]").forEach((el) => { el.hidden = editingId === null; });
  document.querySelectorAll("[data-new]").forEach((el) => { el.hidden = editingId !== null; });
  if (editingId !== null) $("#entry-form-heading").textContent = t("editTitle");
}

function node(tag, text, className) {
  const element = document.createElement(tag);
  if (text !== undefined) element.textContent = text;
  if (className) element.className = className;
  return element;
}

function button(key, action, className = "button") {
  const element = node("button", t(key), className);
  element.type = "button";
  element.addEventListener("click", () => attempt(action));
  return element;
}

async function attempt(action) {
  try { await action(); } catch (error) {
    console.error(error);
    message(error.message in translations[language] ? error.message : "serverMissing");
  }
}

async function api(path, options = {}) {
  if (!backend) throw new Error("serverMissing");
  const headers = new Headers(options.headers || {});
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const response = await fetch(new URL(`api${path}`, backend), { ...options, headers, cache: "no-store" });
  if (!response.ok) {
    let error = "request_failed";
    if ((response.headers.get("content-type") || "").includes("application/json")) {
      error = (await response.json()).error || error;
    } else if (response.status === 413) error = "too_large";
    if (response.status === 401 && token) {
      token = "";
      user = null;
      localStorage.removeItem("vc-token");
      translate();
    }
    throw new Error(error);
  }
  return response;
}

function jsonOptions(data) {
  return {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(data)};
}

function setToken(result) {
  token = result.token;
  user = result.user;
  localStorage.setItem("vc-token", token);
  translate();
}

function card(entry) {
  const article = node("article");
  article.append(node("span", `${t(entry.category)} · ${t(entry.status)}`));
  article.append(node("h3", entry.hidden ? t("protected") : entry.title));
  if (!entry.hidden) article.append(node("p", entry.location));
  article.append(button("view", () => showDetail(entry.id, !guard)));
  return article;
}

function renderCards(container, entries) {
  container.replaceChildren();
  if (!entries.length) container.append(node("p", t("empty")));
  entries.forEach((entry) => container.append(card(entry)));
}

function renderScopePagination(container, scope, result) {
  container.replaceChildren();
  const previous = button("previous", async () => { scopePages[scope]--; await refresh(); }, "button secondary");
  const next = button("next", async () => { scopePages[scope]++; await refresh(); }, "button secondary");
  previous.disabled = scopePages[scope] <= 1;
  next.disabled = scopePages[scope] * pageSize >= result.total;
  container.append(previous, node("span", `${t("page")} ${scopePages[scope]} / ${Math.max(1, Math.ceil(result.total / pageSize))}`), next);
}

function hideViews(view) {
  currentView = view;
  document.querySelectorAll(".view").forEach((section) => { section.hidden = section.id !== view; });
  imageUrls.forEach((url) => URL.revokeObjectURL(url));
  imageUrls = [];
  window.scrollTo(0, 0);
}

async function showView(view) {
  clearMessage();
  if (["submit", "account", "admin"].includes(view) && !user) view = "login";
  if (view === "admin" && !user?.is_admin) throw new Error("forbidden");
  if (view === "submit") {
    editingId = null;
    $("#entry-form").reset();
    restoreDraft();
  }
  hideViews(view);
  translate();
  await refresh();
}

async function refresh() {
  if (currentView === "discover") {
    const params = new URLSearchParams(new FormData($("#filters")));
    params.set("page", String(page));
    if (!guard) params.set("reveal", "1");
    const result = await (await api(`/entries?${params}`)).json();
    total = result.total;
    if (page > 1 && (page - 1) * pageSize >= total) {
      page = Math.max(1, Math.ceil(total / pageSize));
      return refresh();
    }
    renderCards($("#entries"), result.entries);
    $("#results-summary").textContent = `${total} ${t("results")}`;
    $("#page-number").textContent = `${t("page")} ${page} / ${Math.max(1, Math.ceil(total / pageSize))}`;
    $("#previous-page").disabled = page <= 1;
    $("#next-page").disabled = page * pageSize >= total;
  } else if (currentView === "account") {
    $("#account-name").textContent = user.username;
    $("#account-form").elements.username.value = user.username;
    const params = new URLSearchParams({scope: "own", page: String(scopePages.own)});
    if (!guard) params.set("reveal", "1");
    const result = await (await api(`/entries?${params}`)).json();
    if (scopePages.own > 1 && (scopePages.own - 1) * pageSize >= result.total) {
      scopePages.own = Math.max(1, Math.ceil(result.total / pageSize));
      return refresh();
    }
    renderCards($("#my-entries"), result.entries);
    renderScopePagination($("#own-pagination"), "own", result);
  } else if (currentView === "admin") {
    const params = new URLSearchParams({scope: "all", page: String(scopePages.all)});
    if (!guard) params.set("reveal", "1");
    const result = await (await api(`/entries?${params}`)).json();
    if (scopePages.all > 1 && (scopePages.all - 1) * pageSize >= result.total) {
      scopePages.all = Math.max(1, Math.ceil(result.total / pageSize));
      return refresh();
    }
    renderCards($("#admin-entries"), result.entries);
    renderScopePagination($("#admin-pagination"), "all", result);
    const users = (await (await api("/admin/users")).json()).users;
    const container = $("#admin-users");
    container.replaceChildren();
    users.forEach((item) => {
      const article = node("article");
      article.append(node("strong", item.username));
      if (!item.is_admin) article.append(button("deleteUser", async () => {
        if (!confirm(t("deleteUserConfirm"))) return;
        await api(`/admin/users/${item.id}/delete`, jsonOptions({}));
        await refresh();
        message("success");
      }));
      container.append(article);
    });
  } else if (currentView === "detail") {
    await showDetail(selectedId, selectedRevealed);
  }
}

async function showDetail(id, reveal) {
  selectedId = id;
  selectedRevealed = reveal;
  hideViews("detail");
  const entry = (await (await api(`/entries/${id}${reveal ? "?reveal=1" : ""}`)).json()).entry;
  const content = $("#detail-content");
  content.replaceChildren();
  if (entry.hidden) {
    const warning = node("div", undefined, "warning");
    warning.append(node("h2", t("protected")), node("p", t("warning")), button("reveal", () => showDetail(id, true)));
    content.append(warning);
    return;
  }
  content.append(node("p", `${t(entry.category)} · ${t(entry.status)}`), node("h1", entry.title),
    node("p", entry.location), node("p", entry.description, "entry-description"));
  if (entry.username) content.append(node("p", `${t("author")}: ${entry.username}`));
  if (entry.review_note) content.append(node("p", `${t("note")}: ${entry.review_note}`));
  for (const image of entry.images) {
    const response = await api(`/images/${image.id}${reveal ? "?reveal=1" : ""}`);
    const url = URL.createObjectURL(await response.blob());
    imageUrls.push(url);
    const img = node("img", undefined, "detail-image");
    img.src = url;
    img.alt = t(image.kind === "map" ? "mapImage" : "itemImage");
    content.append(img);
  }
  if (user?.is_admin) {
    const controls = node("div", undefined, "moderation panel");
    const label = node("label", t("note"));
    const note = node("input");
    note.maxLength = 500;
    note.value = entry.review_note || "";
    label.append(note);
    controls.append(label);
    for (const [labelKey, action] of [["approve", "approved"], ["reject", "rejected"], ["defer", "pending"], ["delete", "delete"]]) {
      controls.append(button(labelKey, async () => {
        if (action === "delete" && !confirm(t("deleteConfirm"))) return;
        await api(`/admin/entries/${id}`, jsonOptions({action, review_note: note.value, confirmed: reveal || !entry.spoiler}));
        await showView("admin");
        message("success");
      }));
    }
    controls.append(button("edit", () => {
      editingId = id;
      hideViews("submit");
      const form = $("#entry-form");
      form.reset();
      for (const key of ["title", "category", "location", "description"]) form.elements[key].value = entry[key];
      form.elements.spoiler.checked = !!entry.spoiler;
      updatePreview();
      translate();
    }));
    content.append(controls);
  }
}

document.querySelectorAll("[data-view]").forEach((item) => {
  item.addEventListener("click", () => attempt(() => showView(item.dataset.view)));
});
$("#language").addEventListener("click", () => {
  language = language === "de" ? "en" : "de";
  localStorage.setItem("vc-language", language);
  clearMessage();
  translate();
  attempt(refresh);
});
$("#spoiler-toggle").addEventListener("click", () => {
  guard = !guard;
  page = 1;
  selectedRevealed = !guard;
  localStorage.setItem("vc-spoiler-guard", guard ? "on" : "off");
  translate();
  attempt(refresh);
});
$("#logout").addEventListener("click", () => attempt(async () => {
  token = "";
  user = null;
  localStorage.removeItem("vc-token");
  await showView("discover");
  message("loggedOut");
}));
$("#filters").addEventListener("submit", (event) => { event.preventDefault(); page = 1; attempt(refresh); });
$("#previous-page").addEventListener("click", () => { if (page > 1) { page--; attempt(refresh); } });
$("#next-page").addEventListener("click", () => { if (page * pageSize < total) { page++; attempt(refresh); } });
$("#login-form").addEventListener("submit", (event) => {
  event.preventDefault();
  attempt(async () => {
    setToken(await (await api("/login", jsonOptions(Object.fromEntries(new FormData(event.target))))).json());
    event.target.reset();
    await showView("discover");
  });
});
$("#register-form").addEventListener("submit", (event) => {
  event.preventDefault();
  attempt(async () => {
    await api("/register", jsonOptions(Object.fromEntries(new FormData(event.target))));
    event.target.reset();
    await showView("login");
    message("registered");
  });
});
$("#entry-form").addEventListener("submit", (event) => {
  event.preventDefault();
  attempt(async () => {
    const data = new FormData(event.target);
    const editing = editingId !== null;
    if (editing) data.set("confirmed", "1");
    await api(editing ? `/admin/entries/${editingId}/edit` : "/entries", {method: "POST", body: data});
    if (!editing) localStorage.removeItem(`vc-draft-${user.id}`);
    event.target.reset();
    await showView(editing ? "admin" : "account");
    message(editing ? "success" : "submitted");
  });

  const draftFields = ["title", "category", "location", "description", "spoiler", "show_author"];
  function updatePreview() {
    const form = $("#entry-form");
    $("#description-count").textContent = `${form.elements.description.value.length} / 5000`;
    const preview = $("#entry-preview");
    preview.replaceChildren(node("h3", form.elements.title.value), node("p", form.elements.location.value),
      node("p", form.elements.description.value, "entry-description"));
  }
  function saveDraft() {
    if (!user || editingId !== null) return;
    const form = $("#entry-form");
    const draft = {};
    draftFields.forEach((key) => { draft[key] = form.elements[key].type === "checkbox" ? form.elements[key].checked : form.elements[key].value; });
    localStorage.setItem(`vc-draft-${user.id}`, JSON.stringify(draft));
  }
  function restoreDraft() {
    const saved = user && localStorage.getItem(`vc-draft-${user.id}`);
    if (saved) {
      try {
        const draft = JSON.parse(saved);
        draftFields.forEach((key) => {
          if (typeof draft[key] === "boolean" && $("#entry-form").elements[key].type === "checkbox") $("#entry-form").elements[key].checked = draft[key];
          else if (typeof draft[key] === "string" && $("#entry-form").elements[key].type !== "checkbox") $("#entry-form").elements[key].value = draft[key];
        });
        message("draftRestored");
      } catch (error) {
        console.error("Could not restore local draft:", error);
      }
    }
    updatePreview();
  }
  $("#entry-form").addEventListener("input", () => { saveDraft(); updatePreview(); });
  $("#entry-preview").hidden = true;
  $("#preview-toggle").addEventListener("click", () => { $("#entry-preview").hidden = !$("#entry-preview").hidden; updatePreview(); });
  $("#research-form").addEventListener("submit", (event) => {
    event.preventDefault();
    attempt(async () => {
      if (localStorage.getItem(`vc-draft-${user.id}`) && !confirm(t("replaceDraft"))) return;
      const submit = event.target.querySelector("button");
      submit.disabled = true;
      try {
        const result = await (await api("/admin/research", jsonOptions({
          query: event.target.elements.query.value, language,
        }))).json();
        await showView("submit");
        const form = $("#entry-form");
        for (const key of ["title", "category", "location", "description"]) form.elements[key].value = result.draft[key];
        const sources = result.sources.map((source) => `- ${source.title.slice(0, 100)}: ${source.url}`).join("\n");
        form.elements.description.value = `${result.draft.description.slice(0, 2800)}\n\nSources / Quellen:\n${sources}`.slice(0, 5000);
        form.elements.spoiler.checked = true;
        saveDraft();
        updatePreview();
        message("generated");
      } finally {
        submit.disabled = false;
      }
    });
  });
});
$("#account-form").addEventListener("submit", (event) => {
  event.preventDefault();
  attempt(async () => {
    setToken(await (await api("/me", jsonOptions(Object.fromEntries(new FormData(event.target))))).json());
    event.target.reset();
    await refresh();
    message("success");
  });
});
$("#backup").addEventListener("click", () => attempt(async () => {
  const response = await api("/admin/backup", {method: "POST"});
  const url = URL.createObjectURL(await response.blob());
  const link = node("a");
  link.href = url;
  link.download = "vice-companion-backup.sqlite3";
  link.click();
  URL.revokeObjectURL(url);
}));

translate();
attempt(async () => {
  const response = await fetch("./config.json");
  if (!response.ok) throw new Error("serverMissing");
  const config = await response.json();
  backend = new URL(config.backendUrl);
  const local = ["localhost", "127.0.0.1"].includes(backend.hostname);
  if (!(backend.protocol === "https:" || (local && backend.protocol === "http:")) ||
      backend.username || backend.password || backend.search || backend.hash) {
    backend = null;
    throw new Error("serverMissing");
  }
  if (!backend.pathname.endsWith("/")) backend.pathname += "/";
  if (token) {
    try { user = (await (await api("/me")).json()).user; }
    catch (error) { if (error.message !== "login_required") throw error; }
  }
  translate();
  await refresh();
});
if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("./sw.js").catch((error) => console.error("Service worker registration failed:", error));
}
