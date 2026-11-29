// Interactions entre la page et l'API du backend (main.py)

// Numéro de la version choisie dans l'historique (null = aucune)
let selectedVersion = null;


// ===================== Outils =====================

// Appelle une route de l'API et renvoie la réponse JSON.
// Si le serveur renvoie une erreur, on lance une erreur avec son message.
async function api(method, url, data) {
    const options = { method: method };
    if (data) {
        options.headers = { "Content-Type": "application/json" };
        options.body = JSON.stringify(data);
    }
    const response = await fetch(url, options);
    const result = await response.json();
    if (!response.ok) {
        throw new Error(result.error);
    }
    return result;
}

// Affiche un message en haut de la page (type = "success" ou "error")
function showMessage(text, type) {
    const message = document.getElementById("message");
    message.textContent = text;
    message.className = type;
    message.hidden = false;
}

// Crée un <li> avec un texte et une classe (facultative)
function createItem(text, className) {
    const li = document.createElement("li");
    li.textContent = text;
    if (className) {
        li.className = className;
    }
    return li;
}


// ===================== Chargement des infos =====================

// Dossier surveillé (dans l'en-tête)
async function loadFolder() {
    const folders = await api("GET", "/api/folders");
    const name = document.getElementById("folder-name");
    if (folders.length === 0) {
        name.textContent = "aucun (à ajouter dans config.json)";
    } else {
        name.textContent = folders[0].path;
    }
}

// Paramètres : on remplit les deux champs du formulaire
async function loadConfig() {
    const config = await api("GET", "/api/config");
    document.getElementById("check-interval").value = config.check_interval;
    document.getElementById("stabilization-delay").value = config.stabilization_delay;
}

// Place utilisée par history/ (ex : "12.3 Ko")
async function loadStorageSize() {
    const size = await api("GET", "/api/storage");
    document.getElementById("storage-size").textContent = size.text;
}

// Fichiers illisibles : la carte n'est affichée que s'il y en a
async function loadUnreadable() {
    const files = await api("GET", "/api/unreadable");
    const list = document.getElementById("unreadable-list");
    list.innerHTML = "";
    for (const path of files) {
        list.appendChild(createItem(path, "deleted"));   // en rouge
    }
    document.getElementById("unreadable-card").hidden = files.length === 0;
}

// Changements pas encore sauvegardés
async function loadStatus() {
    const changes = await api("GET", "/api/status");
    const list = document.getElementById("pending-list");
    list.innerHTML = "";   // on vide la liste avant de la remplir

    for (const path of changes.added) {
        list.appendChild(createItem("+ " + path, "added"));
    }
    for (const path of changes.modified) {
        list.appendChild(createItem("~ " + path, "modified"));
    }
    for (const path of changes.deleted) {
        list.appendChild(createItem("- " + path, "deleted"));
    }

    if (list.children.length === 0) {
        list.appendChild(createItem("Aucun changement", "empty"));
    }
}

// Historique des versions (la plus récente en premier)
async function loadVersions() {
    const versions = await api("GET", "/api/versions");
    const list = document.getElementById("version-list");
    list.innerHTML = "";

    if (versions.length === 0) {
        list.appendChild(createItem("Aucune version pour l'instant", "empty"));
        return;
    }

    for (const version of versions.reverse()) {
        const c = version.changes;
        const text = "Version " + version.number + " (" + version.type + ") - " + version.date
            + " - " + c.added.length + " ajouté(s), "
            + c.modified.length + " modifié(s), "
            + c.deleted.length + " supprimé(s)";

        const li = createItem(text);
        if (version.number === selectedVersion) {
            li.className = "selected";
        }
        li.addEventListener("click", function () {
            showVersion(version.number);
        });
        list.appendChild(li);
    }
}


// ===================== Détail d'une version =====================

// Affiche la liste des fichiers d'une version
async function showVersion(number) {
    selectedVersion = number;
    const files = await api("GET", "/api/versions/" + number + "/files");

    document.getElementById("detail-title").textContent = "Version " + number;
    document.getElementById("zip-link").href = "/api/versions/" + number + "/zip";
    document.getElementById("detail-empty").hidden = true;
    document.getElementById("detail-content").hidden = false;
    document.getElementById("file-title").hidden = true;
    document.getElementById("file-viewer").hidden = true;

    const list = document.getElementById("file-list");
    list.innerHTML = "";
    if (files.length === 0) {
        list.appendChild(createItem("Aucun fichier", "empty"));
    }
    for (const file of files) {
        const li = createItem(file.path);
        li.addEventListener("click", function () {
            showFile(number, file.path);
        });
        list.appendChild(li);
    }

    loadVersions();   // pour mettre en surbrillance la version choisie
}

// Affiche le contenu d'un fichier d'une ancienne version
async function showFile(number, path) {
    try {
        const url = "/api/versions/" + number + "/file?path=" + encodeURIComponent(path);
        const result = await api("GET", url);

        document.getElementById("file-title").textContent = path;
        document.getElementById("file-title").hidden = false;
        document.getElementById("file-viewer").textContent = result.content;
        document.getElementById("file-viewer").hidden = false;
    } catch (error) {
        showMessage(error.message, "error");
    }
}


// ===================== Actions des boutons =====================

// Bouton "Sauvegarder maintenant"
document.getElementById("save-button").addEventListener("click", async function () {
    try {
        const result = await api("POST", "/api/versions");
        if (result.version === null) {
            showMessage(result.message, "error");
        } else {
            showMessage("Version " + result.version.number + " créée", "success");
        }
        refresh();
    } catch (error) {
        showMessage(error.message, "error");
    }
});

// Formulaire "Paramètres"
document.getElementById("config-form").addEventListener("submit", async function (event) {
    event.preventDefault();   // empêche la page de se recharger
    try {
        await api("POST", "/api/config", {
            check_interval: Number(document.getElementById("check-interval").value),
            stabilization_delay: Number(document.getElementById("stabilization-delay").value),
        });
        showMessage("Paramètres enregistrés", "success");
    } catch (error) {
        showMessage(error.message, "error");
    }
});

// Formulaire "Restaurer"
document.getElementById("restore-form").addEventListener("submit", async function (event) {
    event.preventDefault();
    const target = document.getElementById("restore-target").value.trim();

    const question = target === ""
        ? "Restaurer la version " + selectedVersion + " ? Le dossier surveillé sera remplacé."
        : "Restaurer la version " + selectedVersion + " dans " + target + " ?";
    if (!confirm(question)) {
        return;
    }

    try {
        await api("POST", "/api/versions/" + selectedVersion + "/restore", { target: target });
        showMessage("Version " + selectedVersion + " restaurée", "success");
        refresh();
    } catch (error) {
        showMessage(error.message, "error");
    }
});


// ===================== Démarrage =====================

// Recharge ce qui change tout seul (nouvelles versions auto, fichiers modifiés)
async function refresh() {
    try {
        await loadStatus();
        await loadUnreadable();
        await loadStorageSize();
        await loadVersions();
    } catch (error) {
        showMessage("Impossible de joindre le serveur", "error");
    }
}

async function start() {
    try {
        await loadFolder();
        await loadConfig();
    } catch (error) {
        showMessage("Impossible de joindre le serveur", "error");
    }
    refresh();
    setInterval(refresh, 5000);   // toutes les 5 secondes
}

start();
