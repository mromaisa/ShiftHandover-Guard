function OverviewHealth(props) {
  const h = props.health;
  if (h === undefined) {
    return html`<${Card} title="System status"><${LoadingState} text="Checking system status…"/></${Card}>`;
  }
  if (!h) {
    return html`<${Card} title="System status"><${ErrorState} message="Health endpoint unavailable."/></${Card}>`;
  }
  const offline = h.mode === 'offline';
  return html`<${Card} title="System status">
    <div class="evidence-card-head">
      <div><span class="muted">Health: </span><${StatusBadge} status=${h.status === 'ok' ? 'OK' : 'FAILED'}/></div>
      <span class=${'provenance-chip ' + (offline ? 'simulated' : 'reported')}>${offline ? 'Offline / simulated demo configuration' : 'Gemini configured'}</span>
    </div>
    <p class="muted">${offline
      ? 'Rule-based offline mode is active with fictional, simulated demo data. The AI does not decide closure or approve actions.'
      : 'Gemini mode is configured. Seeded scenario data remains fictional; the model cannot approve, execute or close incidents.'}</p>
  </${Card}>`;
}

function Overview(props) {
  const [invs, setInvs] = useState([]);
  const [incs, setIncs] = useState([]);
  const [pending, setPending] = useState([]);
  const [recent, setRecent] = useState([]);
  const [health, setHealth] = useState(undefined);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState('');
  const [msg, setMsg] = useState('');

  useEffect(() => {
    let live = true;
    Promise.all([api('/investigations'), api('/incidents'), api('/actions/pending')])
      .then(async ([iv, ic, pe]) => {
        if (!live) return;
        setInvs(iv); setIncs(ic); setPending(pe);
        const latest = [...iv].reverse().slice(0, 10);
        const handovers = await api('/handovers').catch(() => []);
        const byHandover = Object.fromEntries(handovers.map(h => [h.id, h]));
        const detailed = await Promise.all(latest.map(async i => {
          const detail = await api('/investigations/' + i.id).catch(() => null);
          return {
            ...i,
            incident_id: detail && detail.incident_id,
            equipment_id: (byHandover[i.handover_id] || {}).equipment_id,
          };
        }));
        if (live) setRecent(detailed);
      })
      .catch(e => { if (live) setLoadError(e.message); })
      .finally(() => { if (live) setLoading(false); });
    return () => { live = false; };
  }, []);

  useEffect(() => {
    let live = true;
    fetch('/health')
      .then(r => r.ok ? r.json() : Promise.reject(new Error('unavailable')))
      .then(d => { if (live) setHealth(d); })
      .catch(() => { if (live) setHealth(null); });
    return () => { live = false; };
  }, []);

  const awaitingReview = new Set(pending.map(p => p.investigation_id)).size;
  const openIncidents = incs.filter(i => i.status !== 'CLOSED').length;
  const completed = invs.filter(i => i.status === 'COMPLETED').length;

  return html`<section>
    <div class="hero">
      <span class="eyebrow">Decision support</span>
      <h1>ShiftHandover Guard</h1>
      <p class="hero-subtitle">Evidence-Based Operational Incident Verification</p>
      <p class="page-desc">A decision-support system that investigates operational handovers, verifies incident evidence against configured requirements, and keeps consequential closure under human control.</p>
      <div class="hero-actions">
        <${DemoButton} navigate=${props.navigate} onError=${setMsg} label="Start Demo Investigation"/>
        <a class="btn btn-secondary" href="#/demos">Browse demo scenarios</a>
      </div>
    </div>
    ${msg && html`<${ErrorState} message=${msg}/>`}
    ${loading && html`<${LoadingState} text="Loading investigations…"/>`}
    ${!loading && html`<div>
      ${loadError && html`<${ErrorState} message=${loadError}/>`}
      ${!loadError && html`<div>
        <div class="card-grid">
          <${MetricCard} label="Total investigations" value=${invs.length} hint="All recorded investigations"/>
          <${MetricCard} label="Investigations awaiting review" value=${awaitingReview} hint="With pending action proposals" accent=${awaitingReview > 0}/>
          <${MetricCard} label="Open incidents" value=${openIncidents} hint="Not yet closed"/>
          <${MetricCard} label="Recently completed investigations" value=${completed} hint="Status COMPLETED"/>
        </div>
        <${SectionHeader} title="Recent investigations" description="Latest investigations, newest first."/>
        ${recent.length === 0
          ? html`<${EmptyState} title="No investigations yet" message="Submit a handover or start the demo investigation."/>`
          : html`<ul class="inv-list">${recent.map(i => html`<li key=${i.id}>
              <div class="evidence-card-head">
                <div>
                  <${StatusBadge} status=${i.status}/> <a href=${'#/run/' + i.id}><strong>Investigation #${i.id}</strong></a>
                </div>
                <small>Handover #${i.handover_id}</small>
              </div>
              <div class="evidence-meta">
                <span>${i.equipment_id ? 'Equipment ' + i.equipment_id : 'Equipment unknown'}</span>
                ${i.incident_id
                  ? html`<a href=${'#/closure/' + i.incident_id}>Incident #${i.incident_id}</a>`
                  : html`<span>No linked incident</span>`}
              </div>
              ${i.summary ? html`<p>${i.summary}</p>` : html`<p class="muted">No summary available.</p>`}
              ${i.error_message && html`<div class="error">${i.error_message}</div>`}
              <div class="links">
                <a href=${'#/run/' + i.id}>View investigation</a>
                <a href=${'#/facts/' + i.id}>Facts</a>
                <a href=${'#/verification/' + i.id}>Verification</a>
                <a href=${'#/review/' + i.id}>Review</a>
                <a href=${i.incident_id ? '#/closure/' + i.incident_id : '#/closure'}>Closure</a>
              </div>
            </li>`)}</ul>`}
      </div>`}
    </div>`}
    <${OverviewHealth} health=${health}/>
  </section>`;
}
Pages.overview = Overview;
