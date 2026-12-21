// Mots et dates du Bac à sable (charte § 11 : jamais une date au format machine à l'écran).
import { dateCourte, dateHeure } from '$lib/dates.ts'

const MOIS = ['janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.']

/** Une date de naissance de personne simulée ou copiée : « 12 mars 1980 », « 14 mai » (sans année), « 1988 » (année seule),
 *  ou la date écrite telle quelle quand elle n'existe pas (« 29 févr. 1951 » : un piège voulu). Vide : « inconnue ». */
export function naissance(texte) {
  const t = String(texte ?? '').trim()
  if (!t) return 'Naissance inconnue'
  const complete = /^(\d{4})-(\d{2})-(\d{2})$/.exec(t)
  if (complete) {
    const lisible = dateCourte(t)
    if (lisible) return lisible
    const m = Number(complete[2])
    return m >= 1 && m <= 12 ? `${Number(complete[3])} ${MOIS[m - 1]} ${complete[1]}` : 'Naissance illisible'
  }
  const sansAnnee = /^--(\d{2})-(\d{2})$/.exec(t)
  if (sansAnnee && Number(sansAnnee[1]) >= 1 && Number(sansAnnee[1]) <= 12) return `${Number(sansAnnee[2])} ${MOIS[Number(sansAnnee[1]) - 1]}, année inconnue`
  if (/^\d{4}$/.test(t)) return `Né en ${t}`
  return 'Naissance illisible'
}

export { dateCourte, dateHeure }

/** Le pluriel français le plus simple : accord(2, 'personne') -> « 2 personnes ». */
export const accord = (n, mot, pluriel = mot + 's') => `${n} ${n > 1 ? pluriel : mot}`
