'use strict';

// All profile fields are untrusted text. Never follow links or render markup in a profile.
const main = document.querySelector('main');
const dialog = document.querySelector('dialog');
const modes = {
  company: ['Company', 'Company guidance applies to products that inherit or extend it.'],
  inherit: ['Inherited', 'Use the company profile for this product.'],
  extend: ['Extended', 'Start with the company profile, then review the product additions and approved exceptions.'],
  independent: ['Independent', 'Use this product’s profile. Organization-wide requirements still apply.'],
  none: ['No profile', 'Ask co-branding to set up a profile when the owner is ready.'],
  unavailable: ['Unavailable', 'Check the profile links and owner before using this guidance.'],
};

function el(tag, text, css) {
  const node = document.createElement(tag);
  if (text) node.textContent = text;
  if (css) node.className = css;
  return node;
}

function group(css, ...children) {
  const box = el('div', '', css);
  box.append(...children);
  return box;
}

function link(route, text, css) {
  const anchor = el('a', text, css);
  anchor.href = '#' + route;
  return anchor;
}

function select(label, options, current) {
  const field = el('select');
  for (const [value, title] of options) field.add(new Option(title, value));
  field.value = current;
  const wrapper = el('label', label);
  wrapper.append(field);
  return wrapper;
}

function count(n, noun) {
  return n + ' ' + noun + (n === 1 ? '' : 's');
}

function intro(kicker, title, description) {
  return group('intro', el('div', kicker, 'tag kicker'), el('h1', title), el('p', description));
}

function note(title, text) {
  return group('note', el('h2', title), el('p', text));
}

// Show only explicit hex samples from visual guidance. Context stays beside the samples.
function palette(section) {
  const colors = new Set(section.text.match(/#[a-f\d]{6}\b/gi)?.map(hex => hex.toUpperCase()));
  const samples = group('samples');
  if (!/^(visual identity|design system|colou?rs|palette)$/i.test(section.title)) return samples;
  for (const color of colors) {
    const canvas = el('canvas');
    canvas.width = canvas.height = 44;
    canvas.setAttribute('aria-hidden', 'true');
    const context = canvas.getContext('2d');
    if (context) {
      context.fillStyle = color;
      context.fillRect(0, 0, 44, 44);
    }
    samples.append(group('swatch', canvas, el('code', color)));
    if (samples.childElementCount === 12) break;
  }
  if (samples.childElementCount) samples.setAttribute('title', 'Colors mentioned in this section');
  return samples;
}

function preview(asset) {
  if (!asset || asset.status !== 'reference' || typeof asset.previewUrl !== 'string'
    || !/^\/preview\/[0-9a-f]{64}\.svg$/.test(asset.previewUrl)) return null;
  const img = el('img');
  img.alt = '';
  img.onerror = () => img.replaceWith(el('span', 'Preview unavailable', 'tag'));
  img.src = asset.previewUrl;
  return group('picture', img);
}

function showAsset({profile, asset, uses}) {
  const heading = el('h2', asset.id || 'Unnamed asset');
  heading.id = 'asset-title';
  const facts = el('dl');
  for (const [title, value] of [
    ['Variant and medium', asset.variant], ['Rights, credit and limits', asset.rights],
    ['Source and version', asset.source], ['Record status', asset.status],
    ['Brand owner', profile.owner], ['Profile', profile.source],
    ['Included in', uses.map(scope => scope.name).join(' · ')],
  ]) facts.append(el('dt', title), el('dd', value || 'Unspecified'));
  const detail = document.querySelector('#detail');
  detail.replaceChildren(heading, el('p', asset.meaning));
  const picture = preview(asset);
  if (picture) detail.append(picture);
  detail.append(facts);
  dialog.showModal();
}

dialog.querySelector('button').onclick = () => dialog.close();

function assetButton(entry) {
  const {asset, profile} = entry;
  const button = el('button', '', 'asset');
  const picture = preview(asset);
  if (picture) button.append(picture);
  button.append(el('span', profile.owner, 'tag'), el('strong', asset.id || 'Unnamed asset'),
    el('span', asset.meaning || asset.variant, 'description'),
    el('span', asset.status || 'Unverified', 'status'));
  button.onclick = () => showAsset(entry);
  return button;
}

function start({scopes, drift}) {
  const company = scopes.find(scope => scope.kind === 'company');
  const products = scopes.filter(scope => scope.kind === 'product');
  const options = scopes.map(scope => [scope.id, scope.name]);
  const catalog = [];
  // Show an inherited row once, searchable under every product that uses its profile.
  const sources = new Map();
  for (const scope of scopes) {
    for (const profile of scope.profiles) {
      if (!sources.has(profile.source)) {
        const uses = [];
        sources.set(profile.source, uses);
        for (const asset of profile.assets) catalog.push({asset, profile, uses});
      }
      sources.get(profile.source).push(scope);
    }
  }

  const heading = scope => modes[scope.mode] || modes.unavailable;
  const route = scope => scope === company ? 'company' : 'guide/' + encodeURIComponent(scope.id);
  const assetsFor = scope => catalog.filter(entry => entry.uses.includes(scope));
  const filters = {scope: '', status: '', query: ''};
  let selected = company;
  let topic = '';

  function catalogLink(scope) {
    const anchor = link('catalog', 'Browse assets →', 'action');
    anchor.onclick = () => Object.assign(filters, {scope: scope.id, status: '', query: ''});
    return anchor;
  }

  function portfolio() {
    const quick = group('quick');
    for (const [page, title, description] of [
      ['company', 'Company identity', company.profiles.length ? company.name + ' · Brand guidance and rights' : 'Review the company profile and its coverage.'],
      ['standards', 'Shared standards', 'Find the guidance that applies to a product.'],
    ]) {
      const anchor = link(page);
      anchor.append(el('strong', title, 'forward'), el('p', description));
      quick.append(anchor);
    }
    const report = link('health', '', 'report forward');
    report.append(el('strong', 'Design drift'), el('span', drift.length ? count(drift.length, 'item') + ' to review' : 'Review profile coverage'));
    main.append(quick, report, intro('Portfolio', 'Product identities', 'Explore each product’s profile, shared guidance and asset references.'));
    if (!products.length) {
      main.append(note('No products registered', 'Products appear here when linked in the program and product tree. You can review company guidance separately.'));
    }
    const cards = group('cards');
    for (const product of products) {
      const card = link(route(product), '', 'card');
      const [mode, summary] = heading(product);
      const guide = product.profiles.at(-1);
      const identity = guide?.sections.find(item => item.title === 'Identity');
      const visual = guide?.sections.find(item => item.title === 'Visual identity');
      const colors = visual && palette(visual);
      const cover = group('cover');
      const sample = guide?.assets.find(item => item.previewUrl && item.status === 'reference');
      const picture = preview(sample);
      if (picture) {
        cover.append(picture, el('span', sample.id, 'tag'));
      } else if (colors?.childElementCount) {
        cover.append(el('span', 'Visual identity · color references', 'tag'), colors);
      } else {
        cover.append(el('span', 'Profile', 'tag'), el('strong', mode));
      }
      const body = group('card-body', el('div', product.programs.join(' · ') || 'Product', 'tag'),
        el('h2', product.name, 'forward'),
        el('p', identity?.text || summary, 'excerpt'),
        el('div', mode + ' · ' + count(assetsFor(product).length, 'asset'), 'meta'));
      card.append(cover, body);
      cards.append(card);
    }
    main.append(cards);
  }

  function profiles(scope, target, filter = '') {
    if (!scope.profiles.length) {
      target.append(note(scope.mode === 'unavailable' ? 'Profile unavailable' : 'No profile configured',
        scope.mode === 'unavailable' ? modes.unavailable[1] : modes.none[1]));
    }
    for (const profile of scope.profiles) {
      const block = el('article', '', 'profile');
      const shared = company.profiles.some(item => item.source === profile.source);
      block.append(group('origin', el('h2', shared ? 'Company profile' : 'Product profile'),
        el('span', 'Owner · ' + (profile.owner || 'Unspecified')), el('code', profile.source)));
      const body = group('sections');
      for (const section of profile.sections) {
        if (filter && filter !== section.title) continue;
        const row = group('section', el('h3', section.title), palette(section));
        if (section.text) row.append(el('p', section.text, 'prose'));
        if (section.title === 'Assets and rights' && profile.assets.length) {
          row.append(catalogLink(scope));
        }
        body.append(row);
      }
      if (!body.childElementCount) body.append(el('p', 'No guidance recorded for this selection.'));
      block.append(body);
      target.append(block);
    }
  }

  function guide(scope) {
    const [mode, summary] = heading(scope);
    main.append(intro(scope === company ? 'Company identity' : 'Product · ' + mode, scope.name,
      scope.profiles.length ? summary : 'Review the scope before selecting a treatment.'));
    const standards = link('standards', 'Check shared standards →', 'action');
    standards.onclick = () => { selected = scope; topic = ''; };
    main.append(group('links', standards, catalogLink(scope)));
    profiles(scope, main);
    const assets = assetsFor(scope);
    if (assets.length) {
      main.append(group('row', el('h2', 'Asset references'), catalogLink(scope)),
        group('cards', ...assets.slice(0, 6).map(assetButton)));
    }
  }

  function standards() {
    main.append(intro('Across the portfolio', 'Shared standards', 'Company defaults apply to inherited and extended profiles. Independent products use their own guidance and still follow organization-wide requirements.'));
    const owner = select('Company or product', options, selected.id);
    const titles = [...new Set(scopes.flatMap(scope => scope.profiles.flatMap(profile =>
      profile.sections.map(item => item.title))))];
    const section = select('Topic', [['', 'All topics'], ...titles.map(title => [title, title])], topic);
    const body = group('guidance');
    const controls = group('controls', owner, section);
    function apply() {
      selected = scopes.find(scope => scope.id === owner.querySelector('select').value);
      topic = section.querySelector('select').value;
      const [mode, summary] = heading(selected);
      body.replaceChildren(group('row', el('h2', mode), link(route(selected), 'Open profile →', 'action')),
        el('p', summary));
      profiles(selected, body, topic);
    }
    controls.onchange = apply;
    main.append(controls, body);
    apply();
  }

  function assets() {
    main.append(intro('Private references', 'Asset catalog', 'Search by meaning, ID, version, medium or rights. Open a reference to check where it applies.'));
    if (!catalog.length) {
      main.append(note('No asset references', 'Use the Assets and rights table in a profile to record a reference. Keep original files in their approved library.'));
      return;
    }
    const search = el('label', 'Search', 'search');
    const query = el('input');
    query.type = 'search';
    query.placeholder = 'Meaning, ID or medium';
    query.value = filters.query;
    search.append(query);
    const owner = select('Company or product', [['', 'All profiles'], ...options], filters.scope);
    const statuses = [...new Set(catalog.map(({asset}) => asset.status))];
    const status = select('Record status', [['', 'All statuses'], ...statuses.map(name => [name, name])], filters.status);
    const reset = el('button', 'Reset');
    const controls = group('controls', search, owner, status, reset);
    const result = el('p', '', 'tag matches');
    result.setAttribute('role', 'status');
    const grid = group('cards');
    function apply() {
      filters.scope = owner.querySelector('select').value;
      filters.status = status.querySelector('select').value;
      filters.query = query.value;
      const terms = filters.query.toLowerCase().trim().split(/\s+/);
      const found = catalog.filter(({profile, asset, uses}) => {
        const text = [profile.owner, profile.source, ...Object.values(asset)].join(' ').toLowerCase();
        return (!filters.scope || uses.some(scope => scope.id === filters.scope))
          && (!filters.status || asset.status === filters.status) && terms.every(term => text.includes(term));
      });
      result.textContent = found.length + ' of ' + count(catalog.length, 'reference');
      grid.replaceChildren(...found.map(assetButton));
      if (!found.length) grid.append(el('p', 'No matching assets. Try another search or reset the filters.'));
    }
    controls.oninput = apply;
    reset.onclick = () => {
      for (const field of controls.querySelectorAll('input, select')) field.value = '';
      apply();
      query.focus();
    };
    main.append(controls, result, grid);
    apply();
  }

  function health() {
    main.append(intro('Local review', 'Design drift', 'Review the profile records. Opening this view does not scan the creative library or verify artwork.'));
    if (!drift.length) main.append(note('No findings recorded', 'File revisions, permissions and final use still need separate checks.'));
    for (const item of drift) {
      const scope = scopes.find(candidate => candidate.id === item.scope);
      const row = note(item.title, item.text);
      if (scope) row.append(link(route(scope), scope.name + ' →', 'action'));
      main.append(row);
    }
    main.append(note('Compare a specific asset', 'Ask co-design-system to check the recorded version against an authorized file. Send any change in use or rights to the brand owner for review.'));
  }

  function render() {
    const key = location.hash.slice(1);
    const scope = products.find(item => route(item) === key);
    const page = ['company', 'standards', 'catalog', 'health'].includes(key) ? key : 'portfolio';
    const views = {portfolio, company: () => guide(company), standards, catalog: assets, health};
    dialog.close();
    main.replaceChildren();
    for (const nav of document.querySelectorAll('nav a')) {
      if (nav.hash === '#' + page) nav.setAttribute('aria-current', 'page');
      else nav.removeAttribute('aria-current');
    }
    if (scope) guide(scope);
    else views[page]();
    document.title = main.querySelector('h1').textContent + ' · Design System';
    window.scrollTo(0, 0);
    main.focus({preventScroll: true});
  }
  window.addEventListener('hashchange', render);
  render();
}

document.querySelector('.skip').onclick = event => {
  event.preventDefault();
  main.focus();
};

fetch('data.json', {cache: 'no-store', mode: 'same-origin', redirect: 'error'})
  .then(response => {
    if (!response.ok) throw new Error();
    return response.json();
  })
  .then(start)
  .catch(() => main.replaceChildren(note('Profiles unavailable', 'Reopen the local viewer from the team checkout.')));
