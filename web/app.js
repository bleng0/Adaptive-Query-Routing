(function () {
  const $ = id => document.getElementById(id);
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const get = u => fetch(u, { cache: 'no-store' }).then(async r => {
    if (!r.ok) {
      let detail = `${r.status}`;
      try { const j = await r.json(); if (j.detail) detail = j.detail; } catch {}
      throw new Error(detail);
    }
    return r.json();
  });

  const INK = '#060606', PAPER = '#F8F8F8', LIME = '#D7F15B', VIOLET = '#7A3FE0';
  const cy = cytoscape({
    container: $('cy'), minZoom: 0.2, maxZoom: 2.5,
    style: [
      { selector: 'node', style: { label: 'data(label)', 'font-family': 'JetBrains Mono, monospace', 'font-size': 12, 'font-weight': 700, color: INK,
          'text-valign': 'center', 'text-halign': 'center', 'text-wrap': 'wrap', 'text-max-width': 110,
          shape: 'rectangle', width: 124, height: 42, 'background-color': PAPER, 'border-width': 1.5, 'border-color': INK } },
      { selector: 'node[?seed]', style: { 'background-color': LIME, 'border-width': 2 } },
      { selector: 'node[?cited]', style: { 'border-color': VIOLET, 'border-width': 3.5 } },
      { selector: 'edge', style: { width: 2, 'line-color': INK, 'target-arrow-color': INK, 'target-arrow-shape': 'triangle', 'arrow-scale': 1.1,
          'curve-style': 'bezier', label: 'data(relation)', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10, 'font-weight': 700, color: INK,
          'text-background-color': PAPER, 'text-background-opacity': 1, 'text-background-padding': 2 } },
    ],
  });

  function fitView() {
    cy.fit(undefined, 40);
    if (cy.zoom() > 1.4) { cy.zoom(1.4); cy.center(); }
  }
  /* cose ignores box and label size, so push whatever overlaps apart. Line labels sit
     midway between their two boxes, so moving a label moves both boxes. */
  function separateNodes() {
    const gap = 16;
    const boxes = cy.nodes().map(n => {
      const d = n.layoutDimensions({ nodeDimensionsIncludeLabels: true });
      return { n, x: n.position('x'), y: n.position('y'), w: d.w + gap, h: d.h + gap, move(dx, dy) { this.x += dx; this.y += dy; } };
    });
    const boxOf = new Map(boxes.map(b => [b.n.id(), b]));
    const labels = cy.edges().filter(e => !e.isLoop()).map(e => {
      const s = boxOf.get(e.source().id()), t = boxOf.get(e.target().id());
      return {
        s, t, w: e.data('relation').length * 6 + 4, h: 14,
        get x() { return (s.x + t.x) / 2; }, get y() { return (s.y + t.y) / 2; },
        move(dx, dy) { s.move(dx, dy); t.move(dx, dy); },
      };
    });
    const sameLine = (a, b) => a.s && b.s && ((a.s === b.s && a.t === b.t) || (a.s === b.t && a.t === b.s));
    const pushApart = items => {
      let moved = false;
      items.forEach((a, i) => items.slice(i + 1).forEach(b => {
        if (sameLine(a, b)) return;
        const dx = b.x - a.x, dy = b.y - a.y;
        const overX = (a.w + b.w) / 2 - Math.abs(dx), overY = (a.h + b.h) / 2 - Math.abs(dy);
        if (overX <= 0.01 || overY <= 0.01) return;
        moved = true;
        const px = overX < overY ? Math.sign(dx || 1) * (overX / 2 + 0.01) : 0;
        const py = overX < overY ? 0 : Math.sign(dy || 1) * (overY / 2 + 0.01);
        a.move(-px, -py); b.move(px, py);
      }));
      return moved;
    };
    for (let pass = 0; pass < 300 && pushApart([...boxes, ...labels]); pass++);
    for (let pass = 0; pass < 1000 && pushApart(boxes); pass++);
    boxes.forEach(b => b.n.position({ x: b.x, y: b.y }));
  }
  $('zin').onclick = () => cy.zoom({ level: cy.zoom() * 1.2, renderedPosition: { x: cy.width() / 2, y: cy.height() / 2 } });
  $('zout').onclick = () => cy.zoom({ level: cy.zoom() / 1.2, renderedPosition: { x: cy.width() / 2, y: cy.height() / 2 } });
  $('fit').onclick = fitView;

  cy.on('tap', 'edge', ev => {
    const cid = ev.target.data('chunk_id');
    const card = document.querySelector(`.src-card[data-chunk-id="${CSS.escape(cid)}"]`);
    if (card) {
      card.scrollIntoView({ behavior: 'smooth', block: 'center' });
      card.classList.add('flash');
      setTimeout(() => card.classList.remove('flash'), 1200);
    }
  });

  let mode = 'auto';
  let loading = false;
  let defaultThreshold = 0.7;
  let usedThreshold = 0.7;  // the one behind the result on screen

  function syncAskBtn() {
    $('ask-btn').disabled = loading || !$('question').value.trim();
  }
  $('question').addEventListener('input', syncAskBtn);

  document.querySelectorAll('.mode-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      mode = btn.dataset.mode;
      document.querySelectorAll('.mode-btn').forEach(b => b.setAttribute('aria-pressed', String(b === btn)));
      syncThreshold();
    });
  });

  /* confidence threshold: sent with each question, used in Auto mode only */
  const thr = $('thr');
  function syncThreshold() {
    const v = Number(thr.value), auto = mode === 'auto';
    thr.disabled = !auto;
    $('thr-box').classList.toggle('off', !auto);
    $('thr-val').textContent = v.toFixed(2);
    $('thr-reset').hidden = !auto || v === defaultThreshold;
    $('thr-note').textContent = !auto ? 'Only used in Auto mode.'
      : v === 0 ? 'The graph is used only when hybrid search finds no answer.'
      : v === 1 ? 'Practically every question goes to the graph.'
      : `Questions scoring below ${v.toFixed(2)} go to the graph.`;
  }
  function thresholdChanged() {
    session.auto.clear();  // a score mixing thresholds would mean nothing
    if (mode === 'auto') $('a-session').textContent = '—';
  }
  thr.addEventListener('input', syncThreshold);
  thr.addEventListener('change', thresholdChanged);
  $('thr-reset').addEventListener('click', () => {
    thr.value = defaultThreshold;
    syncThreshold();
    thresholdChanged();
    thr.focus();
  });
  syncThreshold();

  document.querySelectorAll('.sample-chip').forEach(btn => {
    btn.addEventListener('click', () => {
      $('question').value = btn.dataset.q;
      syncAskBtn();
      askQuestion(btn.dataset.q);
    });
  });

  function renderGraph(res) {
    const hasGraph = !!(res.graph && res.graph.edges && res.graph.edges.length);
    $('zin').disabled = !hasGraph;
    $('zout').disabled = !hasGraph;
    $('fit').disabled = !hasGraph;
    $('graph-empty').hidden = hasGraph;

    if (!hasGraph) {
      cy.elements().remove();
      $('g-count').textContent = '0 nodes · 0 edges';
      $('empty-title').textContent = 'No graph needed';
      $('empty-desc').textContent = res.route === 'vector'
        ? 'Hybrid search was confident enough, so GraphRAG was skipped.'
        : 'No matching graph entities were found.';
      return;
    }

    const seedSet = new Set(res.graph.seeds || []);
    const citedChunks = new Set((res.answer.citations || []).map(c => c.chunk_id));
    const citedNodes = new Set();
    const norm = s => String(s || '').trim().toLowerCase().replace(/\s+/g, ' ').replace(/^the /, '');

    res.graph.edges.forEach(e => {
      if (citedChunks.has(e.chunk_id)) {
        citedNodes.add(norm(e.head));
        citedNodes.add(norm(e.tail));
      }
    });

    const nodeMap = new Map();
    res.graph.edges.forEach(e => {
      [e.head, e.tail].forEach(label => {
        const id = norm(label);
        if (!nodeMap.has(id)) {
          nodeMap.set(id, { data: { id, label, seed: seedSet.has(id), cited: citedNodes.has(id) } });
        }
      });
    });

    const edges = res.graph.edges.map((e, i) => ({
      data: { id: `e${i}`, source: norm(e.head), target: norm(e.tail), relation: e.relation, chunk_id: e.chunk_id },
    }));

    cy.elements().remove();
    cy.add([...nodeMap.values(), ...edges]);
    cy.layout({ name: 'cose', animate: false, padding: 30 }).run();
    separateNodes();
    fitView();
    $('g-count').textContent = `${nodeMap.size} nodes · ${edges.length} edges`;
  }

  /* accuracy: compare the answer with a known one from answer_key.json */
  const qKey = s => String(s || '').toLowerCase().replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
  const answerKey = get('/ui/answer_key.json')
    .then(rows => new Map(rows.map(r => [qKey(r.question), r.expect])))
    .catch(() => null);
  const session = { auto: new Map(), vector: new Map(), graph: new Map() };
  const modeNames = { auto: 'Auto', vector: 'Hybrid only', graph: 'Graph only' };

  // "3" must not match inside "30" or "3,000"
  function hasFact(text, fact) {
    const f = fact.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    const pre = /^\d/.test(fact) ? '(?<!\\d|\\d[.,:])' : '';
    const post = /\d$/.test(fact) ? '(?!\\d|[.,:]\\d)' : '';
    return new RegExp(pre + f + post, 'i').test(text);
  }

  async function renderAccuracy(res) {
    const key = await answerKey;
    const expect = key && key.get(qKey(res.question));
    const chip = $('a-chip');
    const runs = session[res.mode] || session.auto;

    if (!expect) {
      $('a-score').textContent = '—';
      $('a-match').textContent = '—';
      chip.hidden = false; chip.className = 'chip'; chip.textContent = 'Not graded';
      $('a-note').textContent = key
        ? 'No known answer for this question, so its accuracy cannot be measured.'
        : 'The answer key could not be loaded.';
    } else {
      const text = res.answer.text.replace(/\[\d+(?:\s*,\s*\d+)*\]/g, ' ');
      const total = expect.length || 1;
      const hit = expect.length
        ? (res.answer.not_found ? 0 : expect.filter(f => hasFact(text, f)).length)
        : Number(res.answer.not_found);
      runs.set(qKey(res.question), hit === total);
      $('a-score').textContent = `${Math.round((hit / total) * 100)}%`;
      $('a-match').textContent = expect.length ? `${hit} of ${total}` : 'None expected';
      chip.hidden = false;
      chip.className = hit === total ? 'chip lime' : hit ? 'chip' : 'chip red';
      chip.textContent = hit === total ? 'Correct' : hit ? 'Partly correct' : 'Incorrect';
      $('a-note').textContent = expect.length
        ? `Expected: ${expect.join(', ')}`
        : 'Expected: not found, because the documents do not contain this answer.';
    }

    const ok = [...runs.values()].filter(Boolean).length;
    $('a-session-lbl').textContent = `Session · ${modeNames[res.mode] || 'Auto'}`;
    $('a-session').textContent = runs.size ? `${ok}/${runs.size} · ${Math.round((ok / runs.size) * 100)}%` : '—';
  }

  function renderResult(res) {
    const rt = $('route-title');
    rt.innerHTML = res.route === 'vector→graph'
      ? 'HYBRID <span class="arrow">→</span> GRAPH'
      : res.route === 'graph' ? 'GRAPH' : 'HYBRID';

    const sc = $('stage-chip');
    sc.hidden = false;
    if (res.escalation_stage === 'retrieval') {
      sc.className = 'chip violet'; sc.textContent = 'Escalated at retrieval';
    } else if (res.escalation_stage === 'answer') {
      sc.className = 'chip violet'; sc.textContent = 'Escalated after NOT_FOUND';
    } else if (res.route === 'graph') {
      sc.className = 'chip violet'; sc.textContent = 'Graph only';
    } else {
      sc.className = 'chip lime'; sc.textContent = 'Answered by hybrid';
    }

    const cb = $('conf-box');
    if (res.confidence) {
      cb.hidden = false;
      const c = res.confidence;
      $('conf-fill').style.width = `${Math.round(c.score * 100)}%`;
      $('conf-tick').style.left = `${Math.round(usedThreshold * 100)}%`;
      $('conf-val').textContent = c.score.toFixed(2);
      $('m-sim').style.width = `${Math.round(c.top_sim * 100)}%`; $('v-sim').textContent = c.top_sim.toFixed(2);
      $('m-agr').style.width = `${Math.round(c.agreement * 100)}%`; $('v-agr').textContent = c.agreement.toFixed(2);
      $('m-cov').style.width = `${Math.round(c.coverage * 100)}%`; $('v-cov').textContent = c.coverage.toFixed(2);
      $('m-cue').style.width = c.cue ? '100%' : '0%'; $('v-cue').textContent = c.cue ? '-0.15' : '0.00';
      $('reasons').innerHTML = (c.reasons || []).map(r => `<li>${esc(r)}</li>`).join('');
    } else {
      cb.hidden = true;
    }

    const ansHtml = esc(res.answer.text).replace(/\[(\d+)\]/g, (_, n) =>
      `<button type="button" class="cite-btn" data-n="${n}">[${n}]</button>`);
    $('answer-text').innerHTML = `<p>${ansHtml}</p>`;
    $('answer-text').querySelectorAll('.cite-btn').forEach(b => {
      b.addEventListener('click', () => {
        const card = document.querySelector(`.src-card[data-n="${b.dataset.n}"]`);
        if (card) {
          card.scrollIntoView({ behavior: 'smooth', block: 'center' });
          card.classList.add('flash');
          setTimeout(() => card.classList.remove('flash'), 1200);
        }
      });
    });

    const chunkTextMap = new Map();
    (res.hits || []).forEach(h => chunkTextMap.set(h.chunk.id, h.chunk.text));
    if (res.graph && res.graph.chunks) res.graph.chunks.forEach(c => chunkTextMap.set(c.id, c.text));

    const citedIds = new Set((res.answer.citations || []).map(c => c.chunk_id));
    const cards = (res.answer.citations || []).map(c => {
      const full = chunkTextMap.get(c.chunk_id) || c.snippet;
      return `<article class="panel cross src-card" data-n="${c.n}" data-chunk-id="${esc(c.chunk_id)}">
        <div class="src-head"><span class="lbl"><b>[${c.n}]</b> ${esc(c.doc)} › ${esc(c.section)}</span></div>
        <p class="src-snip">${esc(c.snippet)}</p>
        <button type="button" class="toggle-chunk">Show full chunk</button>
        <pre class="src-full" hidden>${esc(full)}</pre>
      </article>`;
    });
    const uncited = (res.hits || []).filter(h => !citedIds.has(h.chunk.id)).map(h =>
      `<div class="uncited-hit"><b>${esc(h.chunk.doc)} › ${esc(h.chunk.section)}</b> · BM25 ${h.bm25_rank ? '#' + h.bm25_rank : '—'} · Vector ${h.vec_rank ? '#' + h.vec_rank : '—'}</div>`
    );
    $('sources-list').innerHTML = (cards.join('') + uncited.join('')) || '<p class="hint">No sources.</p>';
    $('sources-list').querySelectorAll('.toggle-chunk').forEach(btn => {
      btn.addEventListener('click', () => {
        const pre = btn.nextElementSibling;
        pre.hidden = !pre.hidden;
        btn.textContent = pre.hidden ? 'Show full chunk' : 'Hide full chunk';
      });
    });

    $('c-total').textContent = `${res.timings.total_ms} ms`;
    $('c-ret').textContent = `${res.timings.retrieve_ms} ms`;
    $('c-graph').textContent = `${res.timings.graph_ms} ms`;
    $('c-tok').textContent = `${res.tokens}`;
    renderAccuracy(res);

    renderGraph(res);
  }

  async function askQuestion(q) {
    loading = true;
    const threshold = Number(thr.value);
    syncAskBtn();
    $('err-banner').hidden = true;
    $('route-title').textContent = 'Searching…';
    $('ask-btn').textContent = 'Working…';
    $('results-wrap').classList.add('loading');
    try {
      const res = await fetch('/api/ask', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: q, mode, threshold }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || `Error ${res.status}`);
      usedThreshold = threshold;
      renderResult(data);
    } catch (e) {
      $('err-banner').textContent = e.message;
      $('err-banner').hidden = false;
      $('route-title').textContent = 'Error';
    } finally {
      loading = false;
      $('ask-btn').textContent = 'Ask ↗';
      $('results-wrap').classList.remove('loading');
      syncAskBtn();
    }
  }

  $('ask-form').addEventListener('submit', e => {
    e.preventDefault();
    const q = $('question').value.trim();
    if (q) askQuestion(q);
  });

  $('eval-toggle').addEventListener('click', async () => {
    const on = $('eval-toggle').getAttribute('aria-pressed') !== 'true';
    $('eval-toggle').setAttribute('aria-pressed', String(on));
    $('query-view').hidden = on;
    $('eval-view').hidden = !on;
    if (on) {
      try {
        const ev = await get('/api/eval');
        const rows = ['vector', 'graph', 'auto', 'oracle'].map(k => ({ k, ...ev.rows[k] }));
        const bestAcc = Math.max(...rows.map(r => r.overall_acc));
        const trs = rows.map(r => `<tr><td>${esc(r.k)}</td><td>${r.single_acc.toFixed(3)}</td><td>${r.multi_acc.toFixed(3)}</td><td>${r.overall_acc === bestAcc ? `<b>${r.overall_acc.toFixed(3)}</b>` : r.overall_acc.toFixed(3)}</td><td>${(r.avg_ms / 1000).toFixed(2)}</td><td>${Math.round(r.avg_tokens)}</td><td>${(r.escalation_rate * 100).toFixed(0)}%</td></tr>`).join('');
        const ptsAcc = ev.sweep.map((p, i) => `${30 + i * 44},${150 - p.accuracy * 120}`).join(' ');
        const ptsEsc = ev.sweep.map((p, i) => `${30 + i * 44},${150 - p.escalation_rate * 120}`).join(' ');
        $('eval-content').innerHTML = `<table class="eval-table"><thead><tr><th>Route</th><th>Single</th><th>Multi</th><th>Overall</th><th>Avg s</th><th>Tokens</th><th>Esc</th></tr></thead><tbody>${trs}</tbody></table>
          <svg class="sweep-svg" viewBox="0 0 500 180" aria-label="Threshold sweep">
            <polyline fill="none" stroke="#7A3FE0" stroke-width="2.5" points="${ptsAcc}"/>
            <polyline fill="none" stroke="#060606" stroke-width="2" stroke-dasharray="4 3" points="${ptsEsc}"/>
            <text x="30" y="20" font-size="11" fill="#7A3FE0">Accuracy</text>
            <text x="110" y="20" font-size="11" fill="#060606">Escalation rate</text>
          </svg>`;
      } catch (e) {
        $('eval-content').innerHTML = `<p class="hint">No eval yet. Run python eval/run_eval.py</p>`;
      }
    }
  });

  get('/api/stats').then(s => {
    defaultThreshold = s.threshold;
    thr.value = s.threshold;
    syncThreshold();
    $('stats-chip').textContent = `${s.docs} docs · ${s.chunks} chunks · ${s.nodes} nodes`;
    $('model-info').textContent = `${s.llm_model} · Default threshold ${s.threshold}`;
  }).catch(() => {});

  /* resizable split */
  const split = $('split'), div = $('divider');
  function setLeft(pct) {
    pct = Math.max(30, Math.min(80, pct));
    split.style.setProperty('--left', pct + '%');
    div.setAttribute('aria-valuenow', Math.round(pct));
  }
  div.addEventListener('pointerdown', e => {
    div.setPointerCapture(e.pointerId); div.classList.add('drag');
    const move = ev => { if (!ev.buttons) return up(); const r = split.getBoundingClientRect(); setLeft(((ev.clientX - r.left) / r.width) * 100); };
    const up = () => { div.classList.remove('drag'); ['pointermove', 'pointerup', 'pointercancel', 'lostpointercapture'].forEach(t => div.removeEventListener(t, t === 'pointermove' ? move : up)); };
    div.addEventListener('pointermove', move);
    ['pointerup', 'pointercancel', 'lostpointercapture'].forEach(t => div.addEventListener(t, up));
  });
  div.addEventListener('keydown', e => {
    const cur = parseFloat(split.style.getPropertyValue('--left')) || 55, step = e.shiftKey ? 10 : 2;
    const map = { ArrowLeft: cur - step, ArrowRight: cur + step, Home: 30, End: 80, Enter: 55 };
    if (e.key in map) { e.preventDefault(); setLeft(map[e.key]); }
  });

  if (new URLSearchParams(location.search).get('demo') === '1') {
    renderResult({
      route: 'vector→graph', escalation_stage: 'retrieval',
      confidence: { score: 0.42, top_sim: 0.61, agreement: 0.2, coverage: 0.5, cue: true, reasons: ['Best vector match 0.61', 'Keyword and vector results agree on 1 of 5', 'Question asks for a relationship (\'by name\')', 'Score 0.42 < threshold 0.55 → escalate to GraphRAG'] },
      answer: { text: 'Vikram Shah performs the annual security review of Ledgerly [1][2].', citations: [{ n: 1, chunk_id: 'policy_vendor_security#0', doc: 'policy_vendor_security', section: 'Annual Security Review', snippet: 'Any vendor that handles employee personal data needs an annual security review conducted by the IT Security Lead.' }, { n: 2, chunk_id: 'org_chart#1', doc: 'org_chart', section: 'Engineering Division', snippet: 'IT Security Lead: Vikram Shah leads information security...' }] },
      hits: [], graph: { seeds: ['ledgerly'], edges: [{ head: 'Ledgerly', relation: 'processes', tail: 'employee personal data', chunk_id: 'ledgerly_contract_summary#0' }, { head: 'IT Security Lead', relation: 'conducts review', tail: 'personal data vendor', chunk_id: 'policy_vendor_security#0' }, { head: 'Vikram Shah', relation: 'is', tail: 'IT Security Lead', chunk_id: 'org_chart#1' }], chunks: [] },
      timings: { total_ms: 1420, retrieve_ms: 45, graph_ms: 12, llm_ms: 1363 }, tokens: 412,
    });
  }
})();
