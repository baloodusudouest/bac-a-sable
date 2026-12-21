<script>
  // Navigation commune aux applis (charte 0.17.0) : rail à gauche sur PC, barre d'icônes collée en bas sur iPhone
  // (lib/components/Rail.svelte). Entrées, dans cet ordre (format.md § 1) : « À traiter » en premier, les écrans de travail
  // (Applis, l'écran principal, puis Soirée, Personnes, Scénarios, Tentatives), puis « Connexion » et « Réglages » en dernier.
  // Le Journal commun est dans Réglages ; l'ancien écran « Journal » (ce que les applis simulées ont tenté) s'appelle
  // « Tentatives ». L'appli s'ouvre sur son écran principal (ECRAN_PRINCIPAL, lib/config.js) quand l'adresse est vide.
  import { onMount } from 'svelte'
  import { fly } from 'svelte/transition'
  import ListTodo from '@lucide/svelte/icons/list-todo'
  import Boxes from '@lucide/svelte/icons/boxes'
  import MicVocal from '@lucide/svelte/icons/mic-vocal'
  import Users from '@lucide/svelte/icons/users'
  import Clapperboard from '@lucide/svelte/icons/clapperboard'
  import ShieldBan from '@lucide/svelte/icons/shield-ban'
  import SlidersHorizontal from '@lucide/svelte/icons/sliders-horizontal'
  import Network from '@lucide/svelte/icons/network'
  import { api } from '$lib/api.js'
  import { NOM_APPLI, ICONE_APPLI, ECRAN_PRINCIPAL } from '$lib/config.js'
  import Rail from '$lib/components/Rail.svelte'
  import Changelog from '$lib/components/Changelog.svelte'
  import Filigrane from '$lib/Filigrane.svelte'
  import Connexion from './pages/Connexion.svelte'
  import ATraiter from './pages/ATraiter.svelte'
  import Applis from './pages/Applis.svelte'
  import Soiree from './pages/Soiree.svelte'
  import Personnes from './pages/Personnes.svelte'
  import Scenarios from './pages/Scenarios.svelte'
  import Tentatives from './pages/Tentatives.svelte'
  import Reglages from './pages/Reglages.svelte'
  import Services from '$lib/services/Services.svelte'   // écran commun « Connexion » (contrat 3)

  // Menu : À traiter, puis le travail de l'appli, puis Connexion et Réglages
  const onglets = [
    { page: 'a-traiter', nom: 'À traiter', icone: ListTodo },
    { page: 'applis', nom: 'Applis', icone: Boxes },
    { page: 'soiree', nom: 'Soirée', icone: MicVocal },
    { page: 'personnes', nom: 'Personnes', icone: Users },
    { page: 'scenarios', nom: 'Scénarios', icone: Clapperboard },
    { page: 'tentatives', nom: 'Tentatives', icone: ShieldBan },
    { page: 'connexion', nom: 'Connexion', icone: Network },
    { page: 'reglages', nom: 'Réglages', icone: SlidersHorizontal },
  ]
  const connues = onglets.map((o) => o.page)

  let connecte = $state(null)
  let session = $state({ version: '' })
  let page = $state(lirePage())
  let aTraiter = $state(0)
  let changelog = $state(false)
  let retourFocus = $state(null)
  function ouvrirChangelog() { retourFocus = document.activeElement; changelog = true }

  // Adresse vide : écran principal. Adresse connue : cet écran (le « ?tuile=… » d'un lien de l'Anneau est ignoré ici).
  function lirePage() {
    let p = location.hash.replace(/^#\/?/, '').split('?')[0]
    if (p === 'journal') {                 // l'ancien écran « Journal » s'appelle Tentatives (le Journal commun est dans Réglages)
      history.replaceState(null, '', '#/tentatives')
      p = 'tentatives'
    }
    if (!p) return ECRAN_PRINCIPAL
    if (connues.includes(p)) return p
    history.replaceState(null, '', '#/' + ECRAN_PRINCIPAL)
    return ECRAN_PRINCIPAL
  }

  const entrees = $derived(onglets.map((o) => (o.page === 'a-traiter' && aTraiter > 0 ? { ...o, compteur: aTraiter } : o)))

  async function verifier() {
    try {
      const s = await api.get('/api/session')
      session = s
      connecte = s.connecte
      if (connecte) lireATraiter()
    } catch {
      connecte = false
    }
  }

  async function lireATraiter() {
    try { aTraiter = (await api.get('/api/maison/a-traiter')).total ?? 0 } catch { /* le compteur se tait */ }
  }

  async function deconnecter() {
    try { await api.post('/api/deconnexion') } catch { /* déjà déconnecté */ }
    connecte = false
  }

  onMount(() => {
    verifier()
    const id = setInterval(() => { if (connecte) lireATraiter() }, 60000)
    return () => clearInterval(id)
  })
</script>

<svelte:window onhashchange={() => (page = lirePage())} onbac-deconnecte={() => (connecte = false)} />

<!-- 0.1.2 : filigrane sur tous les écrans, connexion comprise (reconnaître une capture du Bac à sable) -->
<Filigrane sousTitre={`Bac à sable ${session.version || ''} — écran de pilotage`.replace('  ', ' ')} />

{#if connecte === false}
  <Connexion onconnecte={verifier} />
{:else if connecte}
  <!-- Modale ouverte : tout le reste est inerte (ni focus, ni lecteur d'écran, ni clic derrière le panneau) -->
  <div class="md:pl-52" inert={changelog}>
    <Rail nom={NOM_APPLI} icone={ICONE_APPLI} {entrees} {page} version={session.version} onversion={ouvrirChangelog} />

    <main
      class="mx-auto max-w-6xl px-[max(1rem,env(safe-area-inset-left))] pt-[calc(1.25rem+env(safe-area-inset-top))] pb-[calc(6rem+env(safe-area-inset-bottom))] md:px-8 md:pt-8 md:pb-10"
    >
      {#key page}
        <div in:fly={{ y: 6, duration: 180 }}>
          {#if page === 'soiree'}
            <Soiree />
          {:else if page === 'personnes'}
            <Personnes />
          {:else if page === 'scenarios'}
            <Scenarios />
          {:else if page === 'tentatives'}
            <Tentatives />
          {:else if page === 'connexion'}
            <!-- vrais liens du Bac à sable, en lecture seule (aucun geste qui écrit) -->
            <Services lectureSeule={true} ondeconnecte={() => (connecte = false)} />
          {:else if page === 'reglages'}
            <Reglages {session} {deconnecter} onversion={ouvrirChangelog} />
          {:else if page === 'a-traiter'}
            <ATraiter onmaj={(n) => (aTraiter = n)} />
          {:else}
            <Applis />
          {/if}
        </div>
      {/key}
    </main>
  </div>
  <Changelog ouvert={changelog} retour={retourFocus} onferme={() => (changelog = false)} />
{/if}
