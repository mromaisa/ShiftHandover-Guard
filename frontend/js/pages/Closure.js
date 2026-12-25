function Closure(props) {
  const id = props.params.id;
  const [incidents, setIncidents] = useState([]);
  const [inc, setInc] = useState(null);
  const [who, setWho] = useState('supervisor');
  const [msg, setMsg] = useState('');
  const [raw, setRaw] = useState('');
  const [loading, setLoading] = useState(true);
  const [loadingInc, setLoadingInc] = useState(false);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let live = true;
    setLoading(true);
    api('/incidents')
      .then(d => { if (live) setIncidents(d); })
      .catch(e => { if (live) setMsg(e.message); })
      .finally(() => { if (live) setLoading(false); });
    return () => { live = false; };
  }, []);

  useEffect(() => {
    setRaw('');
    setMsg('');
    setInc(null);
    if (!id) return undefined;
    let live = true;
    setLoadingInc(true);
    api('/incidents/' + id)
      .then(d => { if (live) setInc(d); })
      .catch(e => { if (live) { setInc(null); setMsg(e.message); } })
      .finally(() => { if (live) setLoadingInc(false); });
    return () => { live = false; };
  }, [id]);

  const close = async () => {
    if (busy) return;
    if (!who.trim()) {
      setMsg('Reviewer name is required.');
      return;
    }
    setBusy(true);
    try {
      setMsg(''); setRaw('');
      setInc(await api(`/incidents/${inc.id}/transition`, {to_state:'CLOSED', actor: who, reason:'Closed after checklist review'}));
    } catch (e) {
      if (e.detail && e.detail.checklist) setInc({...inc, checklist: e.detail.checklist, reasons: e.detail.reasons || []});
      setRaw(JSON.stringify(e.detail === undefined ? e.message : e.detail, null, 2));
      setMsg(e.message);
    } finally {
      setBusy(false);
    }
  };

  return html`<section>
    <${PageHeader}
      eyebrow="Closure"
      title="Incident closure"
      description="Review verification progress for linked incidents. Only an authorised reviewer can close an incident after all deterministic requirements are rechecked."/>
    ${msg && html`<${ErrorState} message=${msg}/>`}

    <${SectionHeader} title="Incidents" description="All recorded incidents, newest last."/>
    ${loading && html`<${LoadingState} text="Loading incidents…"/>`}
    ${!loading && incidents.length === 0
      ? html`<${EmptyState} title="No incidents yet" message="Start an investigation from a handover or a demo scenario to create an incident."/>`
      : !loading && html`<ul class="inv-list">${incidents.map(i => html`<li key=${i.id}>
          <div class="evidence-card-head">
            <div>
              <${StatusBadge} status=${i.status}/>
              <a href=${'#/closure/' + i.id}><strong>Incident #${i.id}</strong></a>
            </div>
            <span class="muted">${i.equipment_id}</span>
          </div>
          <div class="evidence-meta">
            <span>Created: ${i.created_at}</span>
            ${i.closed_by && html`<span>Closed by ${i.closed_by}</span>`}
          </div>
          <div class="links"><a href=${'#/closure/' + i.id}>Open incident</a></div>
        </li>`)}</ul>`}

    ${loadingInc && html`<${LoadingState} text="Loading incident details…"/>`}
    ${inc && html`<div>
      <${SectionHeader} title=${`Incident #${inc.id} — ${inc.equipment_id}`}
        description="Incident status, verification checklist, blocking reasons and append-only transition history."
        actions=${html`<${StatusBadge} status=${inc.status}/>`}/>

      <${Card} title="Verification progress" subtitle="Latest deterministic checklist for this incident.">
        ${(inc.checklist || []).length > 0
          ? html`<${Checklist} items=${inc.checklist}/>`
          : html`<${EmptyState} title="No checklist available" message="Verification results will appear once an investigation is linked."/>`}
        ${(inc.reasons || []).length > 0 && html`<div class="blocking-reasons">
          <h4>Why this incident cannot be closed</h4>
          <ul>${inc.reasons.map((r, n) => html`<li key=${n}>${r}</li>`)}</ul>
        </div>`}
      </${Card}>

      ${inc.status === 'READY_FOR_REVIEW' && html`<${Card} title="Reviewer close action"
        subtitle="All deterministic checks are satisfied. A human reviewer must still close the incident.">
        <label>Reviewer name
          <input value=${who} onChange=${e => setWho(e.target.value)} placeholder="e.g. supervisor" disabled=${busy}/>
          <span class="field-hint">Prototype note: reviewer names are checked against the server allowlist; this is not authentication.</span>
        </label>
        <div class="btn-row">
          <${PrimaryButton} disabled=${busy} busy=${busy} onClick=${close}>
            ${busy ? 'Closing incident…' : 'Close incident'}
          </${PrimaryButton}>
        </div>
      </${Card}>`}
      ${inc.status !== 'READY_FOR_REVIEW' && inc.status !== 'CLOSED' && html`<${Banner} kind="info"
        text=${`Closure is unavailable while the incident is ${inc.status}. The reviewer close action becomes available only from READY_FOR_REVIEW after all requirements are satisfied.`}/>`}

      <${Card} title="Transition history" subtitle="Append-only record of incident state changes.">
        ${(inc.history || []).length === 0
          ? html`<${EmptyState} title="No transitions recorded" message="State changes will appear here."/>`
          : html`<ol class="history-list">${(inc.history || []).map(t => html`<li key=${t.id}>
              <div class="evidence-meta">
                <span class="mono">${t.from_state} → ${t.to_state}</span>
                <${StatusBadge} status=${t.to_state}/>
              </div>
              <div>By ${t.actor} (${t.actor_role})${t.reason ? ': ' + t.reason : ''}</div>
              ${t.created_at && html`<small>${t.created_at}</small>`}
            </li>`)}</ol>`}
        ${(inc.investigation_ids || []).length > 0 && html`<div class="links">
          ${(inc.investigation_ids || []).map(n => html`<a key=${n} href=${'#/run/' + n}>Investigation #${n}</a>`)}
        </div>`}
      </${Card}>

      ${raw && html`<pre class="error">${raw}</pre>`}
    </div>`}
  </section>`;
}
Pages.closure = Closure;
