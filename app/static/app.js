"use strict";

// Interface web de VinciTasks : elle appelle l'API JSON de la même application.
// Les textes saisis par l'utilisateur sont toujours insérés avec textContent,
// jamais avec innerHTML, pour qu'aucun titre ne puisse injecter du code dans la page.

const formulaire = document.getElementById("formulaire");
const champTitre = document.getElementById("titre");
const champPriorite = document.getElementById("priorite");
const filtre = document.getElementById("filtre");
const liste = document.getElementById("liste");
const vide = document.getElementById("vide");
const message = document.getElementById("message");

const LIBELLES = { basse: "Basse", normale: "Normale", haute: "Haute" };

function afficherMessage(texte, erreur = false) {
  message.textContent = texte;
  message.className = erreur ? "message erreur" : "message succes";
}

function creerLigne(tache) {
  const ligne = document.createElement("li");
  ligne.className = tache.done ? "tache terminee" : "tache";

  const badge = document.createElement("span");
  badge.className = "badge " + tache.priorite;
  badge.textContent = LIBELLES[tache.priorite] || tache.priorite;

  const titre = document.createElement("span");
  titre.className = "titre";
  titre.textContent = tache.title;

  ligne.append(badge, titre);

  if (tache.done) {
    const etat = document.createElement("span");
    etat.className = "etat";
    etat.textContent = "Terminée";
    ligne.append(etat);
  } else {
    const bouton = document.createElement("button");
    bouton.type = "button";
    bouton.className = "bouton-secondaire";
    bouton.textContent = "Terminer";
    bouton.addEventListener("click", () => terminer(tache.id));
    ligne.append(bouton);
  }
  return ligne;
}

async function charger() {
  const url = filtre.value ? "/tasks?priorite=" + encodeURIComponent(filtre.value) : "/tasks";
  try {
    const reponse = await fetch(url);
    if (!reponse.ok) {
      throw new Error("HTTP " + reponse.status);
    }
    const taches = await reponse.json();
    liste.replaceChildren(...taches.map(creerLigne));
    vide.hidden = taches.length > 0;
  } catch (erreur) {
    afficherMessage("Impossible de charger les tâches.", true);
  }
}

async function ajouter(evenement) {
  evenement.preventDefault();
  try {
    const reponse = await fetch("/tasks", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title: champTitre.value, priorite: champPriorite.value }),
    });
    if (reponse.ok) {
      champTitre.value = "";
      afficherMessage("Tâche ajoutée.");
      await charger();
    } else {
      const detail = await reponse.json().catch(() => ({}));
      afficherMessage(detail.error || "La tâche n'a pas pu être ajoutée.", true);
    }
  } catch (erreur) {
    afficherMessage("Le service ne répond pas.", true);
  }
}

async function terminer(id) {
  try {
    const reponse = await fetch("/tasks/" + encodeURIComponent(id) + "/done", { method: "POST" });
    if (!reponse.ok) {
      throw new Error("HTTP " + reponse.status);
    }
    await charger();
  } catch (erreur) {
    afficherMessage("Impossible de terminer la tâche.", true);
  }
}

formulaire.addEventListener("submit", ajouter);
filtre.addEventListener("change", charger);
charger();
