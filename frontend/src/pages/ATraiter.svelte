<script>
  // « À traiter » (charte 0.17.0) : une tuile par type de chose qui attend une décision, avec son nombre ; une tuile à 0 ne
  // s'affiche pas ; tout à 0 : « Rien à traiter. », sans bouton. Lu sur GET /api/maison/a-traiter (le même calcul que celui de
  // l'Anneau). Quatre tuiles possibles : « Coupure non prouvée » (rien ne démarre), « Applis en erreur », « Copies à garder ou
  // laisser partir » (des copies de vraies fiches seront effacées dans moins de 5 jours, sauf épinglées) et « Dossier de
  // données » (il refuse l'écriture : jamais acceptable). L'Anneau ouvre cet écran sur une tuile par « #/a-traiter?tuile=<id> ».
  import { onMount } from 'svelte'
  import { api } from '$lib/api.js'
  import Tuile from '$lib/components/Tuile.svelte'
  import Attente from '$lib/components/Attente.svelte'
  import Vide from '$lib/components/Vide.svelte'
  import { Button } from '$lib/components/ui/button/index.js'
  import AllerALaTuile from '$lib/services/AllerALaTuile.svelte'

  let { onmaj = () => {} } = $props()
  let donnees = $state(null)
  let erreur = $state('')
  let lecture = $state(false)

  // Ce que dit chaque tuile et l'écran où l'on s'en occupe : le chiffre seul ne dit pas quoi faire.
  const SUITES = {
    coupure: { texte: "La preuve que rien ne sort n'a pas passé : aucune appli ne démarre tant qu'elle manque.", lien: '#/reglages', libelle: 'Voir la coupure' },
    'applis-en-erreur': { texte: "Une appli n'a pas pu démarrer. Ses erreurs sont dans Tentatives.", lien: '#/tentatives', libelle: 'Voir les tentatives' },
    copies: { texte: 'Ces copies de vraies fiches seront effacées sous 5 jours. Épingle celles que tu veux garder.', lien: '#/personnes', libelle: 'Voir les personnes' },
    donnees: { texte: "Le dossier de données refuse l'écriture : les personnes et les scénarios ne peuvent plus être gardés.", lien: '#/reglages', libelle: 'Voir l\'état' },
  }

  async function lire() {
    lecture = true
    try {
      donnees = await api.get('/api/maison/a-traiter')
      erreur = donnees.erreur || ''
      onmaj(donnees.total ?? 0)
    } catch (err) {
      erreur = err.message
    }
    lecture = false
  }

  onMount(() => {
    lire()
    const id = setInterval(lire, 30000)
    return () => clearInterval(id)
  })

  const tuiles = $derived((donnees?.tuiles ?? []).filter((t) => t.nombre > 0))
</script>

<header class="mb-5">
  <h1 class="titre">À traiter</h1>
</header>

{#if erreur && !donnees?.tuiles?.length}
  <Vide titre="Le calcul ne s'est pas fait." texte={erreur} action={{ libelle: 'Vérifier', onclick: lire }} />
{:else if !donnees}
  <Attente nombre={2} libelle="Lecture de ce qui attend…" />
{:else if tuiles.length === 0}
  <Vide ton="calme" titre="Rien à traiter." />
{:else}
  <div class="grid grid-cols-1 gap-3 sm:grid-cols-2 md:grid-cols-3 md:gap-4">
    {#each tuiles as t (t.id)}
      {@const suite = SUITES[t.id]}
      <div id={t.id} class="min-w-0 outline-none" tabindex="-1">
        <Tuile etiquette={t.nom} class="h-full">
          <p class="chiffre text-affiche">{t.nombre}</p>
          {#if suite}
            <p class="text-secondaire text-muted-foreground">{suite.texte}</p>
            <Button variant="outline" href={suite.lien} class="mt-auto self-start">{suite.libelle}</Button>
          {/if}
        </Tuile>
      </div>
    {/each}
  </div>
  {#if lecture}<p class="sr-only" role="status">Mise à jour…</p>{/if}
{/if}
<AllerALaTuile pret={!!donnees} />
