<script>
  // Scénarios : des personnes + des applis (+ réglages propres à Douze points). 0.4.0 : « Jouer » remet toute la
  // maison simulée à zéro, y verse le scénario (carnet, Douze points, Gazette : les applis branchées) et ouvre l'appli
  // avec celles qu'elle lit. Les applis encore en démo s'ouvrent sur les données de démonstration de leur dépôt.
  // 0.11.0 (charte 0.17.0) : un seul bouton plein par bloc (« Créer le scénario » ; « Jouer sur … » en contour), choix des
  // applis et des personnes en boutons du socle, « Supprimer » par appui maintenu (BoutonMaintenu) et noté au Journal
  // (annulable tant que le numéro est libre), date de la dernière partie écrite « 20 déc. 2026, 11:06 ».
  import { onMount } from 'svelte'
  import { api } from '$lib/api.js'
  import { Button } from '$lib/components/ui/button/index.js'
  import BoutonMaintenu from '$lib/components/BoutonMaintenu.svelte'
  import Attente from '$lib/components/Attente.svelte'
  import Vide from '$lib/components/Vide.svelte'
  import { dateHeure, accord } from '$lib/format.js'
  import Play from '@lucide/svelte/icons/play'
  import Copy from '@lucide/svelte/icons/copy'
  import Pin from '@lucide/svelte/icons/pin'
  import LoaderCircle from '@lucide/svelte/icons/loader-circle'

  let scenarios = $state(null)
  let applis = $state([])
  let personnes = $state([])
  let message = $state('')
  let joue = $state('')             // « sid:appli » en cours
  let reglages = $state({ douze_telephones: 6, douze_chansons: 12 })

  const vide = () => ({ nom: '', applis: [], personnes: [], telephones: 6, chansons: 12, pays: '', cloturee: false })
  let nouveau = $state(vide())

  const nomAppli = (id) => applis.find((a) => a.id === id)?.nom ?? id
  const versees = (id) => applis.find((a) => a.id === id)?.personnes
  const nomDe = (p) => [p.prenom, p.nom].filter(Boolean).join(' ') || 'Sans nom'

  async function lire() {
    const [s, a, p, r] = await Promise.all([api.get('/api/scenarios'), api.get('/api/applis'), api.get('/api/personnes'),
                                            api.get('/api/reglages')])
    scenarios = s.scenarios
    applis = a.applis
    personnes = p.personnes
    reglages = r.reglages
  }

  function basculer(liste, valeur) {
    return liste.includes(valeur) ? liste.filter((x) => x !== valeur) : [...liste, valeur]
  }

  async function creer(e) {
    e.preventDefault()
    message = ''
    const corps = { nom: nouveau.nom, applis: nouveau.applis, personnes: nouveau.personnes, reglages: {} }
    if (nouveau.applis.includes('douze-points'))
      corps.reglages['douze-points'] = {
        telephones: Number(nouveau.telephones), chansons: Number(nouveau.chansons), cloturee: !!nouveau.cloturee,
        ...(nouveau.pays.trim() ? { pays: nouveau.pays.split(',').map((x) => x.trim()).filter(Boolean) } : {}),
      }
    try {
      await api.post('/api/scenarios', corps)
      nouveau = { ...vide(), telephones: reglages.douze_telephones, chansons: reglages.douze_chansons }
      message = 'Scénario créé.'
      lire()
    } catch (err) {
      message = err.message
    }
  }

  async function jouer(s, appli) {
    const onglet = appli === 'douze-points' ? null : window.open('', '_blank')
    joue = `${s.id}:${appli}`
    message = ''
    try {
      const r = await api.post(`/api/scenarios/${s.id}/jouer`, { appli })
      if (appli === 'douze-points') location.hash = '#/soiree'
      else if (onglet) onglet.location = r.adresse
      const ouvertes = (r.ouvertes || []).join(', ')
      message = r.versees ? `Maison remise à zéro ; ${accord(r.personnes, 'personne')} versée${r.personnes > 1 ? 's' : ''}. Lancées : ${ouvertes}.`
                          : `Maison remise à zéro. ${nomAppli(appli)} est encore en démo : elle s'ouvre sur les données de son dépôt.`
    } catch (err) {
      onglet?.close()
      message = err.message
    }
    joue = ''
    lire()
  }

  async function geste(promesse) {
    try { await promesse } catch (err) { message = err.message }
    lire()
  }

  onMount(lire)
</script>

<header class="mb-6">
  <h1 class="titre">Scénarios</h1>
  <p class="mt-1 max-w-prose text-secondaire text-muted-foreground">
    Jouer un scénario remet toute la maison simulée à zéro et y verse ses personnes : carnet, Douze points et la Gazette
    se parlent comme dans la vraie maison. Rejouer, c'est repartir du même point.
  </p>
</header>

<form class="flex flex-col gap-4 rounded-2xl border bg-card p-5" onsubmit={creer}>
  <h2 class="text-courant font-medium">Nouveau scénario</h2>
  <label class="flex flex-col gap-1 text-secondaire">Nom
    <input bind:value={nouveau.nom} required maxlength="80" placeholder="Soirée à huit, anniversaire d'été…"
           class="h-10 max-w-md rounded-lg border border-input bg-transparent px-3 text-courant" />
  </label>
  <fieldset class="flex flex-col gap-2">
    <legend class="mb-1 text-secondaire">Applis</legend>
    <div class="flex flex-wrap gap-1.5">
      {#each applis as a (a.id)}
        <Button size="sm" variant={nouveau.applis.includes(a.id) ? 'secondary' : 'outline'} aria-pressed={nouveau.applis.includes(a.id)}
                onclick={() => (nouveau.applis = basculer(nouveau.applis, a.id))}>
          {a.nom}
        </Button>
      {/each}
    </div>
  </fieldset>
  <fieldset class="flex flex-col gap-2">
    <legend class="mb-1 flex items-center gap-3 text-secondaire">
      Personnes ({nouveau.personnes.length} sur {personnes.length})
      <Button variant="link" size="sm" onclick={() => (nouveau.personnes = personnes.map((p) => p.id))}>toutes</Button>
      <Button variant="link" size="sm" onclick={() => (nouveau.personnes = [])}>aucune</Button>
    </legend>
    {#if personnes.length}
      <div class="flex flex-wrap gap-1.5">
        {#each personnes as p (p.id)}
          <Button size="sm" variant={nouveau.personnes.includes(p.id) ? 'secondary' : 'outline'} aria-pressed={nouveau.personnes.includes(p.id)}
                  onclick={() => (nouveau.personnes = basculer(nouveau.personnes, p.id))} class="max-w-60 truncate">
            {nomDe(p)}
          </Button>
        {/each}
      </div>
    {:else}
      <p class="text-secondaire text-muted-foreground">Aucune personne : <a href="#/personnes" class="text-app-texte underline">en inventer</a> d'abord.</p>
    {/if}
  </fieldset>
  {#if nouveau.applis.includes('douze-points')}
    <fieldset class="flex flex-wrap gap-4">
      <legend class="mb-1 text-secondaire">Douze points</legend>
      <label class="flex flex-col gap-1 text-secondaire">Téléphones simulés
        <input type="number" min="0" max="60" bind:value={nouveau.telephones} class="h-10 w-24 rounded-lg border border-input bg-transparent px-3 text-courant" />
      </label>
      <label class="flex flex-col gap-1 text-secondaire">Chansons
        <input type="number" min="1" max="26" bind:value={nouveau.chansons} class="h-10 w-24 rounded-lg border border-input bg-transparent px-3 text-courant" />
      </label>
      <label class="flex min-w-60 flex-1 flex-col gap-1 text-secondaire">Pays (facultatif, séparés par des virgules)
        <input bind:value={nouveau.pays} placeholder="Portugal, Pologne, Moldavie…" maxlength="400"
               class="h-10 rounded-lg border border-input bg-transparent px-3 text-courant" />
      </label>
      <label class="flex basis-full items-center gap-2 text-secondaire">
        <input type="checkbox" bind:checked={nouveau.cloturee} class="size-4 accent-[var(--primary)]" />
        Soirée déjà clôturée (jouée jusqu'au bout : carnet la reçoit, la Gazette peut en faire son numéro)
      </label>
      <p class="basis-full text-petit text-muted-foreground">Les invités sans téléphone simulé restent libres pour de vrais iPhone.</p>
    </fieldset>
  {/if}
  <Button type="submit" class="self-start" attente={!nouveau.nom || !nouveau.applis.length}
          pourquoi="Donne un nom au scénario et choisis au moins une appli.">Créer le scénario</Button>
</form>

{#if message}<p class="mt-4 text-secondaire" role="status">{message}</p>{/if}

{#if scenarios === null}
  <Attente nombre={2} libelle="Lecture des scénarios…" class="mt-6" />
{:else}
<ul class="mt-6 grid gap-3 md:grid-cols-2">
  {#each scenarios as s (s.id)}
    <li class="flex min-w-0 flex-col gap-3 rounded-2xl border bg-card p-4">
      <div class="flex items-start gap-2">
        <div class="min-w-0 flex-1">
          <h2 class="truncate text-courant font-medium">{s.nom}</h2>
          <p class="text-petit text-muted-foreground">
            {accord(s.personnes.length, 'personne')}{s.reglages?.['douze-points']?.cloturee ? ', soirée déjà clôturée' : ''}{s.joue_le ? `, joué le ${dateHeure(s.joue_le)}` : ', jamais joué'}
          </p>
        </div>
        <Button variant="ghost" size="icon-sm" data-selection="propre" aria-pressed={s.epingle}
                aria-label={s.epingle ? 'Désépingler' : 'Épingler (ses copies de vraies fiches ne sont pas effacées)'}
                title={s.epingle ? 'Désépingler' : 'Épingler (ses copies de vraies fiches ne sont pas effacées)'}
                onclick={() => geste(api.put(`/api/scenarios/${s.id}`, { epingle: !s.epingle }))}
                class="-my-1 -mr-1 border-transparent text-muted-foreground aria-pressed:text-app-texte">
          <Pin class="size-4" aria-hidden="true" />
        </Button>
      </div>
      <div class="flex flex-wrap gap-1.5">
        {#each s.applis as a, i}
          <Button variant="outline" onclick={() => jouer(s, a)} disabled={!!joue}>
            {#if joue === `${s.id}:${a}`}<LoaderCircle class="size-3.5 animate-spin" aria-hidden="true" />{:else}<Play class="size-3.5" aria-hidden="true" />{/if}
            Jouer sur {nomAppli(a)}{versees(a) ? '' : ' (encore en démo)'}
          </Button>
        {/each}
      </div>
      <div class="mt-auto flex gap-1.5">
        <Button variant="ghost" class="text-muted-foreground" onclick={() => geste(api.post(`/api/scenarios/${s.id}/dupliquer`))}>
          <Copy class="size-3.5" aria-hidden="true" />Dupliquer
        </Button>
        <!-- Supprimer : appui maintenu (PC), « Supprimer » puis « Valider » (écran tactile) ; noté au Journal, annulable -->
        <BoutonMaintenu forme="icone" nom="Supprimer" class="ml-auto" onconfirme={() => geste(api.del(`/api/scenarios/${s.id}`))} />
      </div>
    </li>
  {:else}
    <li class="md:col-span-2"><Vide titre="Aucun scénario pour l'instant." texte="Un scénario réunit des applis et des personnes à rejouer." /></li>
  {/each}
</ul>
{/if}
