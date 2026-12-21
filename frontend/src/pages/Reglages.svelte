<script>
  // « Réglages » (charte 0.17.0, format.md § 8) : seulement ce qui est propre au Bac à sable, regroupé par fonction ; puis le
  // commun, toujours dans cet ordre : Restaurer les réglages, Journal, lignes d'état, version et déconnexion.
  //  - « La soirée simulée » : les valeurs par défaut de la soirée Douze points (un seul « Enregistrer », en pourtour seul
  //    tant que rien n'a changé) ;
  //  - « La coupure » : la preuve que rien ne sort de la maison simulée (« Vérifier » refait l'essai) ;
  //  - « Applis embarquées » : les versions que contient cette image (information, rien à régler).
  //  - Le Bac à sable n'a aucun réglage secret ; aucun nom de variable ni d'identifiant n'est à l'écran.
  import { onMount } from 'svelte'
  import { api } from '$lib/api.js'
  import { NOM_APPLI } from '$lib/config.js'
  import { dateCourte } from '$lib/dates.ts'
  import { Button } from '$lib/components/ui/button/index.js'
  import Champ from '$lib/components/Champ.svelte'
  import Journal from '$lib/components/Journal.svelte'
  import Repliable from '$lib/components/Repliable.svelte'
  import ShieldCheck from '@lucide/svelte/icons/shield-check'
  import ShieldAlert from '@lucide/svelte/icons/shield-alert'

  let { session, deconnecter, onversion = () => {} } = $props()

  // Noms affichés des réglages : UNE seule table, celle du serveur (REGLAGES_LIBELLES, rendue par GET /api/reglages dans
  // `noms`), la même que celle du Journal. Tant qu'elle n'est pas lue, ou pour une clé inconnue : jamais le nom technique.
  let noms = $state({})
  const nom = (cle) => noms[cle] ?? 'Un autre réglage'

  // ------------------------------------------------------------ la soirée simulée
  let reglages = $state(null)
  let brouillon = $state({ douze_tempo: 4, douze_telephones: 6, douze_chansons: 12 })
  let messageReglages = $state('')
  let erreurs = $state({})            // { clé du champ: phrase }
  let enregistrement = $state(false)
  let journal = $state(null)          // le Journal est rechargé par journal.lire(), jamais recréé
  const CLES = ['douze_tempo', 'douze_telephones', 'douze_chansons']
  const modifie = $derived(!!reglages && CLES.some((k) => Number(brouillon[k]) !== reglages[k]))

  function prendre(r, tableau) {
    if (tableau) noms = tableau
    reglages = { douze_tempo: r.douze_tempo ?? 4, douze_telephones: r.douze_telephones ?? 6, douze_chansons: r.douze_chansons ?? 12 }
    brouillon = { ...reglages }
  }

  async function lireReglages() {
    try {
      const rep = await api.get('/api/reglages')
      prendre(rep.reglages, rep.noms)
    } catch (err) {
      messageReglages = err.message
    }
  }

  async function enregistrer(e) {
    e.preventDefault()
    enregistrement = true
    erreurs = {}
    messageReglages = ''
    try {
      const corps = Object.fromEntries(CLES.map((k) => [k, Number(brouillon[k])]))
      prendre((await api.put('/api/reglages', corps)).reglages)
      messageReglages = 'Réglages enregistrés.'
      journal?.lire()
    } catch (err) {
      if (err.champ) erreurs = { [err.champ]: err.message }
      else messageReglages = err.message
    }
    enregistrement = false
  }

  // ------------------------------------------------------------ la coupure (autotest)
  let autotest = $state(null)
  let essai = $state(false)
  let synthese = $state(null)
  async function lireCoupure() {
    ;[autotest, synthese] = await Promise.all([api.get('/api/autotest'), api.get('/api/synthese')])
  }
  async function verifier() {
    essai = true
    try { autotest = await api.post('/api/autotest') } catch (err) { messageReglages = err.message }
    essai = false
  }

  // ------------------------------------------------------------ restaurer
  let dates = $state(null)          // null : pas encore demandé
  let choisie = $state('')
  let apercu = $state(null)         // { le, version, differences }
  let confirmer = $state(false)
  let messageRestaurer = $state('')
  let attente = $state(false)
  let lectureDates = $state(false)

  async function lireDates() {
    messageRestaurer = ''
    lectureDates = true
    try {
      dates = (await api.get('/api/restaurer')).dates
      if (dates.length && !choisie) await choisir(dates[0])
    } catch (err) {
      dates = []
      messageRestaurer = err.message
    }
    lectureDates = false
  }

  async function choisir(le) {
    choisie = le
    apercu = null
    confirmer = false
    messageRestaurer = ''
    if (!le) return
    try {
      apercu = await api.get('/api/restaurer?le=' + encodeURIComponent(le))
    } catch (err) {
      messageRestaurer = err.message
    }
  }

  async function restaurer() {
    attente = true
    try {
      const r = await api.post('/api/restaurer', { le: choisie })
      prendre(r.reglages)
      messageRestaurer = `${r.appliques.length} réglage${r.appliques.length > 1 ? 's' : ''} restauré${r.appliques.length > 1 ? 's' : ''}`
        + (r.ignores.length ? ` ; ignoré${r.ignores.length > 1 ? 's' : ''} (valeur d'une autre version) : ${r.ignores.map(nom).join(', ')}.` : '.')
      apercu = { ...apercu, differences: [] }
      journal?.lire()
    } catch (err) {
      messageRestaurer = err.message
    }
    confirmer = false
    attente = false
  }

  function valeur(v) {
    if (v === true) return 'oui'
    if (v === false) return 'non'
    if (v === '' || v === null || v === undefined) return '(vide)'
    if (Array.isArray(v)) return v.length ? v.join(', ') : '(vide)'
    if (typeof v === 'object') return v.regle ? 'réglé' : '(vide)'
    return String(v)
  }

  // ------------------------------------------------------------ lignes d'état (GET /api/etat)
  let etat = $state(null)
  let erreurEtat = $state(false)
  async function lireEtat() {
    try { etat = await api.get('/api/etat') } catch { erreurEtat = true }
  }

  onMount(() => {
    lireReglages()
    lireEtat()
    lireCoupure()
  })
</script>

<header class="mb-5">
  <h1 class="titre">Réglages</h1>
</header>

<div class="grid gap-3 md:grid-cols-2 md:gap-4">
  <section class="flex min-w-0 flex-col gap-4 rounded-2xl border bg-card p-5" aria-label="La soirée simulée">
    <div>
      <h2 class="text-intertitre font-semibold">La soirée simulée</h2>
      <p class="mt-1 text-secondaire text-muted-foreground">Les valeurs de départ de la soirée Douze points. L'Anneau en garde une copie chaque nuit.</p>
    </div>
    {#if !reglages}
      <p class="text-secondaire text-muted-foreground" role="status">{messageReglages || 'Lecture des réglages…'}</p>
    {:else}
      <form class="flex flex-col gap-4" onsubmit={enregistrer}>
        <Champ label="Secondes entre deux notes d'un téléphone" erreur={erreurs.douze_tempo}>
          <input id="douze-tempo" type="number" min="0" max="120" step="0.5" bind:value={brouillon.douze_tempo} aria-invalid={erreurs.douze_tempo ? 'true' : undefined}
                 class="h-11 w-28 rounded-lg border border-input bg-transparent px-3 text-courant outline-none focus:border-ring aria-invalid:border-destructive md:h-10" />
        </Champ>
        <Champ label="Téléphones simulés" erreur={erreurs.douze_telephones}>
          <input id="douze-telephones" type="number" min="0" max="60" bind:value={brouillon.douze_telephones} aria-invalid={erreurs.douze_telephones ? 'true' : undefined}
                 class="h-11 w-28 rounded-lg border border-input bg-transparent px-3 text-courant outline-none focus:border-ring aria-invalid:border-destructive md:h-10" />
        </Champ>
        <Champ label="Chansons" erreur={erreurs.douze_chansons}>
          <input id="douze-chansons" type="number" min="1" max="26" bind:value={brouillon.douze_chansons} aria-invalid={erreurs.douze_chansons ? 'true' : undefined}
                 class="h-11 w-28 rounded-lg border border-input bg-transparent px-3 text-courant outline-none focus:border-ring aria-invalid:border-destructive md:h-10" />
        </Champ>
        <div class="flex flex-wrap items-center gap-3">
          <Button type="submit" variant={modifie ? 'default' : 'outline'} attente={!modifie} disabled={enregistrement}>{enregistrement ? 'Enregistrement…' : 'Enregistrer'}</Button>
          {#if messageReglages}<p class="text-secondaire" role="status">{messageReglages}</p>{/if}
        </div>
      </form>
    {/if}
  </section>

  <section class={['flex min-w-0 flex-col gap-4 rounded-2xl border p-5', autotest && !autotest.ok ? 'border-destructive/60 bg-destructive/10' : 'bg-card']} aria-label="La coupure">
    <div>
      <h2 class="flex items-center gap-2 text-intertitre font-semibold">
        {#if !autotest}La coupure{:else if autotest.ok}<ShieldCheck class="size-5 text-app-texte" aria-hidden="true" />Rien ne sort{:else}<ShieldAlert class="size-5 text-destructive" aria-hidden="true" />Coupure non prouvée{/if}
      </h2>
      <p class="mt-1 text-secondaire text-muted-foreground">
        Chaque essai part d'un processus monté comme une appli simulée. Le Bac à sable lui-même peut joindre carnet, pour copier
        de vraies fiches, sans jamais transmettre cet accès aux applis.
      </p>
    </div>
    {#if autotest}
      <p class="text-secondaire">{autotest.message}</p>
      {#if autotest.essais?.length}
        <Repliable titre="Essais de sortie" nombre={autotest.essais.length}>
          <ul class="grid gap-x-6 gap-y-1 text-secondaire sm:grid-cols-2">
            {#each autotest.essais as e}
              <li class="flex justify-between gap-3">
                <span class="truncate">{e.cible}</span>
                <span class={e.passe ? 'text-destructive' : 'text-muted-foreground'}>{e.passe ? 'joignable' : e.motif}</span>
              </li>
            {/each}
          </ul>
        </Repliable>
      {/if}
      <div><Button variant="outline" onclick={verifier} disabled={essai}>{essai ? 'Essai…' : 'Vérifier'}</Button></div>
    {:else}
      <p class="text-secondaire text-muted-foreground" role="status">Lecture de la coupure…</p>
    {/if}
  </section>

  {#if synthese}
    <section class="flex min-w-0 flex-col gap-3 rounded-2xl border bg-card p-5 md:col-span-2" aria-label="Applis embarquées">
      <Repliable titre="Applis embarquées" nombre={synthese.embarquees.length}>
        <ul class="divide-y text-secondaire">
          {#each synthese.embarquees as a (a.id)}
            <li class="flex justify-between gap-3 py-1.5">
              <span>{a.nom}</span>
              <span class="tabular-nums text-muted-foreground">{a.installee ? a.version : 'absente de cette image'}</span>
            </li>
          {/each}
        </ul>
      </Repliable>
      <p class="text-petit text-muted-foreground">Mémoire : le Bac à sable {synthese.memoire_bac_mo} Mo, les applis lancées {synthese.memoire_applis_mo} Mo.</p>
    </section>
  {/if}

  <section class="flex min-w-0 flex-col gap-4 rounded-2xl border bg-card p-5 md:col-span-2" aria-label="Restaurer les réglages">
    <div>
      <h2 class="text-intertitre font-semibold">Restaurer les réglages</h2>
      <p class="mt-1 text-secondaire text-muted-foreground">Reprendre les réglages d'un jour gardé par l'Anneau. Seuls les réglages de l'appli changent.</p>
    </div>
    {#if dates === null}
      <div><Button variant="outline" onclick={lireDates} disabled={lectureDates}>{lectureDates ? 'Lecture…' : 'Voir les sauvegardes'}</Button></div>
    {:else if dates.length === 0}
      <p class="text-secondaire text-muted-foreground" role="status">{messageRestaurer || "L'Anneau n'a encore aucune sauvegarde de cette appli."}</p>
      <div><Button variant="outline" onclick={lireDates} disabled={lectureDates}>Vérifier</Button></div>
    {:else}
      <Champ label="Sauvegarde du">
        <select
          id="date-sauvegarde"
          value={choisie}
          onchange={(e) => choisir(e.currentTarget.value)}
          class="h-11 min-w-0 rounded-lg border border-input bg-card px-3 text-courant outline-none focus:border-ring md:h-10"
        >
          {#each dates as d}<option value={d}>{dateCourte(d)}</option>{/each}
        </select>
      </Champ>
      {#if apercu}
        {#if apercu.differences.length === 0}
          <p class="text-secondaire text-muted-foreground">Rien ne diffère des réglages actuels.</p>
        {:else}
          <ul class="flex flex-col divide-y rounded-xl border" aria-label="Différences">
            {#each apercu.differences as d}
              <li class="flex min-w-0 flex-col gap-0.5 px-3 py-2 text-secondaire">
                <span class="font-medium">{nom(d.cle)}</span>
                <span class="min-w-0 break-words text-muted-foreground">
                  {valeur(d.actuel)} <span aria-hidden="true">→</span><span class="sr-only">devient</span> <span class="text-foreground">{valeur(d.sauve)}</span>
                </span>
              </li>
            {/each}
          </ul>
          {#if confirmer}
            <div class="flex flex-wrap items-center gap-2" role="group" aria-label="Confirmer la restauration">
              <span class="text-secondaire">Remplacer {apercu.differences.length} réglage{apercu.differences.length > 1 ? 's' : ''} ?</span>
              <Button variant="valider" onclick={restaurer} disabled={attente}>Confirmer</Button>
              <Button variant="outline" onclick={() => (confirmer = false)}>Annuler</Button>
            </div>
          {:else}
            <div><Button onclick={() => (confirmer = true)}>Restaurer</Button></div>
          {/if}
        {/if}
      {/if}
      {#if messageRestaurer}<p class="text-secondaire" role="status">{messageRestaurer}</p>{/if}
    {/if}
  </section>

  <div class="min-w-0 md:col-span-2"><Journal bind:this={journal} /></div>

  <section class="rounded-2xl border bg-card p-5 md:col-span-2" aria-label="État">
    <h2 class="text-intertitre font-semibold">État</h2>
    <dl class="mt-3 grid gap-x-6 gap-y-2 text-secondaire sm:grid-cols-[auto_1fr]">
      <dt class="text-muted-foreground">Données</dt>
      <dd>{#if etat}{etat.donnees_ecriture ? 'écriture possible' : 'écriture refusée'}{:else if erreurEtat}état indisponible{:else}lecture…{/if}</dd>
      <dt class="text-muted-foreground">Écriture</dt>
      <dd>ici seulement, jamais chez les vrais services</dd>
    </dl>
  </section>
</div>

<p class="mt-6 flex items-center justify-between gap-3 text-secondaire text-muted-foreground">
  <Button variant="ghost" onclick={onversion} aria-haspopup="dialog" aria-label={`Nouveautés de la version ${session.version}`}>{NOM_APPLI} {session.version}</Button>
  <Button variant="outline" onclick={deconnecter}>Se déconnecter</Button>
</p>
