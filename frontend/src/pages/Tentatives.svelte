<script>
  // Tentatives : ce que les applis simulées ont tenté. « A écrit » : une écriture reçue par un faux service (elle serait
  // partie chez le vrai). « Sortie refusée » : la garde a bloqué une connexion vers l'extérieur.
  // 0.11.0 (charte 0.17.0) : cet écran s'appelait « Journal » ; ce nom est réservé au Journal commun de toutes les applis
  // (Réglages). Le détail technique (adresse, requête) est dans un « Détail » replié, jamais d'emblée ; l'heure s'écrit
  // « 20 déc. 2026, 11:06 ».
  import { onMount, onDestroy } from 'svelte'
  import { api } from '$lib/api.js'
  import { dateHeure } from '$lib/format.js'
  import RefreshCw from '@lucide/svelte/icons/refresh-cw'
  import { Button } from '$lib/components/ui/button/index.js'
  import Attente from '$lib/components/Attente.svelte'
  import Vide from '$lib/components/Vide.svelte'

  const SORTES = { ecriture: 'A écrit', sortie_refusee: 'Sortie refusée', nom_refuse: 'Nom non résolu' }
  let applis = $state([])
  let appli = $state('')
  let sorte = $state('')
  let j = $state(null)
  let erreurLecture = $state('')
  let minuteur
  // 0.1.4 : onglet « Erreurs de l'appli » (fin du journal du processus simulé)
  let vue = $state('ecritures')
  let sortie = $state(null)
  async function lireSortie() {
    if (!appli) { sortie = null; return }
    sortie = await api.get(`/api/applis/${appli}/sortie?lignes=400`)
  }

  async function lire() {
    try {
      if (vue === 'sortie') await lireSortie()
      else {
        const params = new URLSearchParams({ appli, sorte, limite: '400' })
        j = await api.get('/api/tentatives?' + params)
      }
      erreurLecture = ''
    } catch (err) {
      erreurLecture = err.message
    }
  }

  const nomAppli = (id) => applis.find((a) => a.id === id)?.nom ?? 'Une appli'
  // Une phrase du quotidien par ligne ; la requête, l'adresse et le nom cherché vont dans « Détail », replié.
  function phrase(x) {
    const qui = nomAppli(x.appli)
    if (x.sorte === 'ecriture') return `${qui} aurait écrit chez un vrai service : tout s'est arrêté dans la fausse maison.`
    if (x.sorte === 'sortie_refusee') return `${qui} a voulu sortir de la maison simulée : la garde a refusé.`
    if (x.sorte === 'nom_refuse') return `${qui} a cherché une adresse sur internet : la garde a refusé.`
    return `${qui} : autre chose.`
  }
  const detail = (x) => (x.sorte === 'ecriture' ? `${x.action} chez ${x.service}` : x.vers || x.nom || '') + (x.motif ? ` — ${x.motif}` : '')

  onMount(async () => {
    applis = (await api.get('/api/applis')).applis
    lire()
    minuteur = setInterval(lire, 5000)
  })
  onDestroy(() => clearInterval(minuteur))
</script>

<header class="mb-6">
  <h1 class="titre">Tentatives</h1>
  <p class="mt-1 max-w-prose text-secondaire text-muted-foreground">
    Ce que les applis simulées ont tenté, et qui serait parti chez les vrais services. Rien n'est sorti : tout s'est arrêté
    dans la fausse maison ou à la garde.
  </p>
</header>

<div class="mb-3 flex flex-wrap gap-1.5">
  {#each [['ecritures', 'Écritures et sorties'], ['sortie', "Erreurs de l'appli"]] as [v, nom]}
    <Button size="sm" variant={vue === v ? 'secondary' : 'outline'} aria-pressed={vue === v} onclick={() => { vue = v; lire() }}>{nom}</Button>
  {/each}
</div>

<div class="mb-4 flex flex-wrap items-center gap-2">
  <select bind:value={appli} onchange={lire} aria-label="Appli" class="h-10 rounded-lg border border-input bg-transparent px-2 text-secondaire">
    <option value="">Toutes les applis</option>
    {#each applis as a (a.id)}<option value={a.id}>{a.nom}</option>{/each}
  </select>
  {#if vue === 'ecritures'}
    {#each [['', 'Tout'], ...Object.entries(SORTES)] as [k, nom]}
      <Button size="sm" variant={sorte === k ? 'secondary' : 'outline'} aria-pressed={sorte === k} onclick={() => { sorte = k; lire() }}>{nom}</Button>
    {/each}
  {/if}
  <Button variant="ghost" onclick={lire}><RefreshCw class="size-3.5" aria-hidden="true" />Relire</Button>
  {#if j && vue === 'ecritures'}
    <span class="ml-auto text-secondaire text-muted-foreground">
      {j.compte.ecriture} écriture{j.compte.ecriture > 1 ? 's' : ''}, {j.compte.sortie_refusee + j.compte.nom_refuse} sortie{j.compte.sortie_refusee + j.compte.nom_refuse > 1 ? 's' : ''} refusée{j.compte.sortie_refusee + j.compte.nom_refuse > 1 ? 's' : ''}
    </span>
  {/if}
</div>

{#if erreurLecture}<p class="mb-3 text-secondaire text-destructive" role="alert">{erreurLecture}</p>{/if}

{#if vue === 'sortie'}
  {#if !appli}
    <Vide titre="Choisis une appli." texte="Tu verras la fin de son journal de fonctionnement, erreurs comprises." />
  {:else if sortie}
    <p class="mb-2 text-secondaire text-muted-foreground">
      {sortie.erreurs} erreur{sortie.erreurs > 1 ? 's' : ''} dans le journal de fonctionnement de l'appli ({sortie.total} lignes).
    </p>
    {#if sortie.lignes.length}
      <!-- le texte brut de l'outil n'est jamais montré d'emblée : « Détail » replié -->
      <details class="rounded-2xl border bg-card p-4">
        <summary class="cursor-pointer text-secondaire">Détail : les {sortie.lignes.length} dernières lignes</summary>
        <pre class="mt-3 max-h-[70vh] overflow-auto text-petit leading-relaxed whitespace-pre-wrap break-all">{sortie.lignes.join('\n')}</pre>
      </details>
    {:else}
      <Vide titre="Rien d'écrit pour l'instant." texte="L'appli n'a encore rien écrit dans son journal de fonctionnement, ou n'a jamais été lancée." />
    {/if}
  {:else}
    <Attente forme="liste" nombre={3} libelle="Lecture du journal de l'appli…" />
  {/if}
{:else if j}
  {#if j.lignes.length}
    <ul class="flex flex-col divide-y rounded-2xl border bg-card">
      {#each j.lignes as x, i (i)}
        <li class="flex flex-col gap-1 px-4 py-3 text-secondaire">
          <div class="flex flex-wrap items-baseline gap-x-3 gap-y-1">
            <span class={['font-medium', x.sorte === 'ecriture' ? 'text-app-texte' : 'text-muted-foreground']}>{SORTES[x.sorte] ?? 'Autre'}</span>
            <span class="tabular-nums text-muted-foreground">{dateHeure(x.quand)}</span>
          </div>
          <p>{phrase(x)}</p>
          {#if detail(x)}
            <details class="text-muted-foreground">
              <summary class="cursor-pointer text-petit">Détail</summary>
              <p class="mt-1 break-all text-petit">{detail(x)}</p>
            </details>
          {/if}
        </li>
      {/each}
    </ul>
  {:else}
    <Vide ton="calme" titre="Rien pour l'instant." texte="Ouvre une appli et fais-y quelque chose qui écrit : ce qui serait parti chez un vrai service apparaît ici." />
  {/if}
{:else}
  <Attente forme="liste" nombre={4} libelle="Lecture des tentatives…" />
{/if}
