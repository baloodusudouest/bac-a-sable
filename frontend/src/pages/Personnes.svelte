<script>
  // Personnes : inventées (avec liens de famille), pièges (cas limites), copies de vraies fiches de carnet
  // (prénom, nom, naissance, genre seulement ; effacées après 30 jours sauf épinglées).
  // 0.11.0 (charte 0.17.0) : « Effacer » se confirme par un appui maintenu (BoutonMaintenu) et se note au Journal ; les
  // filtres et l'épingle sont des boutons du socle ; la date de naissance s'écrit « 12 mars 1980 », jamais « 1980-03-12 » ;
  // le nom des variables de la stack n'est plus à l'écran (la fiche carnet de Connexion les dit).
  import { onMount } from 'svelte'
  import { api, ORIGINES } from '$lib/api.js'
  import { Button } from '$lib/components/ui/button/index.js'
  import BoutonMaintenu from '$lib/components/BoutonMaintenu.svelte'
  import Attente from '$lib/components/Attente.svelte'
  import Vide from '$lib/components/Vide.svelte'
  import { naissance, accord } from '$lib/format.js'
  import WandSparkles from '@lucide/svelte/icons/wand-sparkles'
  import UserPlus from '@lucide/svelte/icons/user-plus'
  import Search from '@lucide/svelte/icons/search'
  import Pin from '@lucide/svelte/icons/pin'

  let donnees = $state(null)
  let filtre = $state('')
  let message = $state('')
  let nombre = $state(8)
  let variete = $state(50)
  let recherche = $state('')
  let fiches = $state(null)
  let choisies = $state(new Set())
  let attente = $state(false)

  const parId = $derived(Object.fromEntries((donnees?.personnes ?? []).map((p) => [p.id, p])))
  const affichees = $derived((donnees?.personnes ?? []).filter((p) => !filtre || p.origine === filtre))
  const compte = (o) => (donnees?.personnes ?? []).filter((p) => p.origine === o).length
  const nomDe = (p) => [p.prenom, p.nom].filter(Boolean).join(' ') || 'Sans nom'
  const RELATIONS = { frere: 'frère de', soeur: 'sœur de', conjoint: 'conjoint de', parent: 'parent de', enfant: 'enfant de', ami: 'ami de' }

  async function lire() {
    donnees = await api.get('/api/personnes')
  }

  async function faire(promesse, texte) {
    attente = true
    message = ''
    try {
      const r = await promesse
      message = typeof texte === 'function' ? texte(r) : texte
      await lire()
    } catch (err) {
      message = err.message
    }
    attente = false
  }

  const inventer = () => faire(api.post('/api/personnes/inventer', { nombre: Number(nombre), variete: Number(variete) }),
                                (r) => `${accord(r.ajoutees.length, 'personne')} inventée${r.ajoutees.length > 1 ? 's' : ''}.`)
  const pieges = () => faire(api.post('/api/personnes/pieges'), (r) => `${accord(r.ajoutees.length, 'piège')} ajouté${r.ajoutees.length > 1 ? 's' : ''}.`)
  const epingler = (p) => faire(api.put(`/api/personnes/${p.id}`, { epinglee: !p.epinglee }), '')
  const effacer = (corps, texte) => faire(api.post('/api/personnes/effacer', corps), (r) => `${accord(r.effacees, 'personne')} ${texte}.`)

  async function chercher(e) {
    e?.preventDefault()
    message = ''
    try {
      const r = await api.get('/api/carnet/personnes?q=' + encodeURIComponent(recherche))
      fiches = r.fiches
      choisies = new Set()
    } catch (err) {
      fiches = null
      message = err.message
    }
  }

  async function copier() {
    await faire(api.post('/api/personnes/copier', { carnet_ids: [...choisies] }), (r) => `${accord(r.ajoutees.length, 'fiche')} copiée${r.ajoutees.length > 1 ? 's' : ''}.`)
    chercher()
  }

  function basculer(id) {
    const n = new Set(choisies)
    n.has(id) ? n.delete(id) : n.add(id)
    choisies = n
  }

  onMount(lire)
</script>

<header class="mb-6">
  <h1 class="titre">Personnes</h1>
  <p class="mt-1 max-w-prose text-secondaire text-muted-foreground">
    Les gens des scénarios. Les numéros inventés sont dans la tranche réservée à la fiction et les adresses en
    example.org : personne ne peut être joint.
  </p>
</header>

<div class="grid gap-3 lg:grid-cols-3">
  <section class="flex flex-col gap-3 rounded-2xl border bg-card p-5">
    <h2 class="text-courant font-medium">Inventer</h2>
    <label class="flex flex-col gap-1 text-secondaire">Combien
      <input type="number" min="1" max="200" bind:value={nombre} class="h-10 w-24 rounded-lg border border-input bg-transparent px-3 text-courant" />
    </label>
    <label class="flex flex-col gap-1 text-secondaire">Fiches incomplètes et liens : {variete} %
      <input type="range" min="0" max="100" step="10" bind:value={variete} class="accent-[var(--app)]" />
    </label>
    <div class="mt-auto flex flex-wrap gap-1.5">
      <Button onclick={inventer} disabled={attente}><WandSparkles class="size-3.5" aria-hidden="true" />Inventer</Button>
      <Button variant="outline" onclick={pieges} disabled={attente}>Ajouter les pièges</Button>
    </div>
  </section>

  <section class="flex flex-col gap-3 rounded-2xl border bg-card p-5 lg:col-span-2">
    <h2 class="text-courant font-medium">Copier depuis carnet</h2>
    {#if donnees && !donnees.copie_carnet}
      <p class="text-secondaire text-muted-foreground">
        carnet n'est pas relié au Bac à sable : la copie ne peut pas lire ses fiches. La copie lit carnet sans jamais y écrire.
      </p>
      <Button variant="outline" href="#/connexion" class="self-start">Voir Connexion</Button>
    {:else}
      <form class="flex gap-1.5" onsubmit={chercher}>
        <input type="search" bind:value={recherche} placeholder="Prénom ou nom" aria-label="Chercher dans carnet"
               class="h-10 min-w-0 flex-1 rounded-lg border border-input bg-transparent px-3 text-courant" />
        <Button type="submit" variant="outline"><Search class="size-3.5" aria-hidden="true" />Chercher</Button>
      </form>
      {#if fiches}
        <ul class="divide-y text-secondaire">
          {#each fiches as f (f.carnet_id)}
            <li>
              <label class="flex items-center gap-3 py-2">
                <input type="checkbox" class="size-4 accent-[var(--app)]" disabled={f.copiee}
                       checked={choisies.has(f.carnet_id)} onchange={() => basculer(f.carnet_id)} />
                <span class="flex-1">{f.prenom} {f.nom}</span>
                <span class="text-petit text-muted-foreground">{f.copiee ? 'déjà copiée' : f.naissance ? naissance(f.naissance) : 'sans date'}</span>
              </label>
            </li>
          {:else}
            <li class="py-2 text-muted-foreground">Aucune fiche ne correspond.</li>
          {/each}
        </ul>
        <Button class="self-start" attente={!choisies.size} pourquoi="Coche d'abord les fiches à copier." onclick={copier} disabled={attente}>
          <UserPlus class="size-3.5" aria-hidden="true" />Copier {choisies.size || ''} fiche{choisies.size > 1 ? 's' : ''}
        </Button>
      {/if}
      <p class="text-petit text-muted-foreground">
        Gardé : prénom, nom, naissance, genre. Effacé après {donnees?.duree_copies_jours ?? 30} jours, sauf épinglé.
      </p>
    {/if}
  </section>
</div>

{#if message}<p class="mt-4 text-secondaire" role="status">{message}</p>{/if}

{#if donnees}
  <section class="mt-6">
    <div class="mb-3 flex flex-wrap items-center gap-2">
      <h2 class="mr-2 text-intertitre font-light tracking-tight">{donnees.personnes.length} personnes</h2>
      {#each [['', 'Toutes'], ['inventee', 'Inventées'], ['piege', 'Pièges'], ['reelle', 'Copies']] as [o, nom]}
        <Button size="sm" variant={filtre === o ? 'secondary' : 'outline'} aria-pressed={filtre === o} onclick={() => (filtre = o)}>
          {nom}{o ? ` (${compte(o)})` : ''}
        </Button>
      {/each}
      {#if affichees.length}
        <!-- Efface pour de bon : appui maintenu (PC), « Supprimer » puis « Valider » (écran tactile) -->
        <BoutonMaintenu forme="bouton" nom={filtre ? 'Effacer celles-ci' : 'Tout effacer'} class="ml-auto"
                        onconfirme={() => effacer(filtre ? { origine: filtre } : { tout: true }, 'effacée' + (affichees.length > 1 ? 's' : '') + ' pour de bon')} />
      {/if}
    </div>
    {#if affichees.length}
      <ul class="grid gap-2 sm:grid-cols-2 xl:grid-cols-3">
        {#each affichees as p (p.id)}
          <li class={['flex min-w-0 flex-col gap-1 rounded-xl border p-3 text-secondaire', p.origine === 'reelle' ? 'border-primary/40' : 'bg-card']}>
            <div class="flex items-start gap-2">
              <span class="min-w-0 flex-1 truncate font-medium" title={nomDe(p)}>{nomDe(p)}</span>
              <span class="shrink-0 text-petit text-muted-foreground">{ORIGINES[p.origine]}</span>
              <Button variant="ghost" size="icon-sm" data-selection="propre" aria-pressed={p.epinglee} aria-label={p.epinglee ? 'Désépingler' : 'Épingler'}
                      title={p.epinglee ? 'Désépingler' : 'Épingler'} onclick={() => epingler(p)}
                      class="-my-1 -mr-1 border-transparent text-muted-foreground aria-pressed:text-app-texte">
                <Pin class="size-3.5" aria-hidden="true" />
              </Button>
            </div>
            <span class="text-muted-foreground">
              {naissance(p.naissance)}{p.ville ? `, ${p.ville}` : ''}
            </span>
            {#if p.liens?.length}
              <span class="text-petit text-muted-foreground">
                {p.liens.filter((l) => parId[l.vers]).map((l) => `${RELATIONS[l.relation] ?? l.relation} ${nomDe(parId[l.vers])}`).join(' ; ')}
              </span>
            {/if}
            {#if p.note}<span class="text-petit text-app-texte">{p.note}</span>{/if}
          </li>
        {/each}
      </ul>
    {:else}
      <Vide titre="Personne ici pour l'instant." texte="Invente-en quelques-unes, ou ajoute les pièges." action={{ libelle: 'Inventer des personnes', onclick: inventer }} />
    {/if}
  </section>
{:else}
  <Attente forme="liste" nombre={4} libelle="Lecture des personnes…" class="mt-6" />
{/if}
