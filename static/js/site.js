(function () {
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];

  // Thème clair / sombre
  $$('[data-theme-bouton]').forEach(b => b.addEventListener('click', () => {
    const t = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
    document.documentElement.dataset.theme = t;
    try { localStorage.setItem('dm-theme', t); } catch (e) {}
  }));

  // Tiroirs (menu, filtres)
  $$('[data-ouvre]').forEach(b => b.addEventListener('click', () => $(b.dataset.ouvre).showModal()));
  $$('dialog').forEach(d => d.addEventListener('click', e => {
    if (e.target === d || e.target.closest('[data-ferme]')) d.close();
  }));

  // Recherche avec suggestions
  const champ = $('#recherche'), boite = $('#propositions');
  if (champ) {
    let minuterie, requete;
    const el = (t, c, txt) => { const n = document.createElement(t); if (c) n.className = c; if (txt) n.textContent = txt; return n; };
    const fermer = () => { boite.hidden = true; champ.setAttribute('aria-expanded', 'false'); };
    const ouvrir = () => { boite.hidden = false; champ.setAttribute('aria-expanded', 'true'); };
    const depart = [...boite.childNodes].map(n => n.cloneNode(true));
    const montrer = d => {
      boite.replaceChildren();
      if (d.rayons.length) boite.append(el('p', '', 'Rayons'));
      d.rayons.forEach(r => { const a = el('a', '', r.nom); a.href = r.url; boite.append(a); });
      if (d.produits.length) boite.append(el('p', '', 'Produits'));
      d.produits.forEach(p => {
        const a = el('a'); a.href = p.url;
        const v = el('span', 'v'); if (p.image) { const i = el('img'); i.src = p.image; i.alt = ''; v.append(i); }
        const n = el('span'); n.append(el('b', '', p.nom), el('br'), el('small', 'doux', p.marque));
        a.append(v, n, el('span', 'px', p.prix)); boite.append(a);
      });
      if (!boite.children.length) boite.append(el('p', '', 'Aucun résultat pour cette recherche.'));
      ouvrir();
    };
    const chercher = () => {
      const q = champ.value.trim();
      if (requete) requete.abort();
      if (q.length < 2) { boite.replaceChildren(...depart.map(n => n.cloneNode(true))); return ouvrir(); }
      requete = new AbortController();
      fetch(champ.dataset.url + '?q=' + encodeURIComponent(q), { signal: requete.signal })
        .then(r => r.json()).then(montrer).catch(() => {});
    };
    champ.addEventListener('input', () => { clearTimeout(minuterie); minuterie = setTimeout(chercher, 180); });
    champ.addEventListener('focus', chercher);
    champ.addEventListener('keydown', e => {
      const liens = $$('a', boite), i = liens.findIndex(a => a.classList.contains('vise'));
      if (e.key === 'Escape') return fermer();
      if (e.key === 'Enter' && i >= 0) { e.preventDefault(); liens[i].click(); }
      if ((e.key === 'ArrowDown' || e.key === 'ArrowUp') && liens.length) {
        e.preventDefault(); if (i >= 0) liens[i].classList.remove('vise');
        const n = (i + (e.key === 'ArrowDown' ? 1 : -1) + liens.length) % liens.length;
        liens[n].classList.add('vise'); liens[n].scrollIntoView({ block: 'nearest' });
      }
    });
    document.addEventListener('click', e => { if (!e.target.closest('.cherche')) fermer(); });
  }

  // Grandes bannières
  const scene = $('.scene'), bans = scene ? $$('.ban', scene) : [];
  if (bans.length > 1) {
    const points = $('.points', scene); let actuel = 0, arret = matchMedia('(prefers-reduced-motion: reduce)').matches;
    const aller = n => {
      actuel = n;
      bans.forEach((b, i) => b.classList.toggle('on', i === n));
      $$('button', points).forEach((b, i) => b.setAttribute('aria-current', i === n));
      points.classList.toggle('clair', bans[n].classList.contains('fonce'));
    };
    bans.forEach((_, i) => {
      const b = document.createElement('button'); b.type = 'button'; b.setAttribute('aria-label', 'Bannière ' + (i + 1));
      b.addEventListener('click', () => { arret = true; aller(i); }); points.append(b);
    });
    aller(0);
    setInterval(() => { if (!arret && !scene.matches(':hover,:focus-within')) aller((actuel + 1) % bans.length); }, 6500);
  }

  // Onglets de l'accueil
  $$('.tabs').forEach(t => $$('button', t).forEach(b => b.addEventListener('click', () => {
    $$('button', t).forEach(x => { const on = x === b; x.setAttribute('aria-selected', on); $('#' + x.getAttribute('aria-controls')).hidden = !on; });
  })));

  // Fiche produit : choix de l'état, du stockage, de la couleur
  const donnees = $('#offres');
  if (donnees) {
    const offres = JSON.parse(donnees.textContent), form = $('#achat');
    const fcfa = n => Math.round(n).toString().replace(/\B(?=(\d{3})+$)/g, '\u202f') + '\u00a0FCFA';
    const axes = $$('.axe', form).map(f => f.dataset.axe);
    let choix = { ...offres[0].attrs };
    const colle = (o, c) => axes.filter(a => o.attrs[a] === c[a]).length;
    // Offre la plus proche des choix en cours, avec la valeur imposée
    const proche = (axe, val) => offres.filter(o => o.attrs[axe] === val)
      .sort((a, b) => colle(b, choix) - colle(a, choix) || a.prix - b.prix)[0];
    const peindre = o => {
      choix = { ...o.attrs };
      $('#id_offre').value = o.id;
      $('#prix').textContent = fcfa(o.prix);
      const eco = o.compare && o.compare > o.prix;
      $('#compare').textContent = eco ? fcfa(o.compare) : ''; $('#economie').hidden = !eco;
      if (eco) $('#economie').textContent = fcfa(o.compare - o.prix) + ' de moins';
      $('#dispo').textContent = o.type === 'OCCASION' ? 'Pièce unique, disponible' : o.stock <= 3 ? 'Plus que ' + o.stock + ' en stock' : 'En stock';
      $$('.option input', form).forEach(i => {
        const p = proche(i.name, i.value);
        i.checked = choix[i.name] === i.value;
        $('small', i.parentNode).textContent = fcfa(p.prix);
        i.parentNode.classList.toggle('loin', colle(p, choix) < axes.length - 1);
      });
      $('#specs').replaceChildren(...Object.entries({ ...o.carac, 'État': o.attrs['État'] }).map(([k, v]) => {
        const tr = document.createElement('tr'); [k, v].forEach(x => { const td = document.createElement('td'); td.textContent = x; tr.append(td); }); return tr;
      }));
    };
    form.addEventListener('change', e => { if (e.target.matches('.option input')) peindre(proche(e.target.name, e.target.value)); });
    peindre(offres[0]);
  }

  // Commande : champs de livraison
  const mode = $('#mode');
  if (mode) {
    const zone = $('#livraison'), maj = () => {
      const l = mode.value === 'LIVRAISON'; zone.hidden = !l;
      $$('[data-requis]', zone).forEach(i => { i.required = l; });
    };
    mode.addEventListener('change', maj); maj();
  }
})();
