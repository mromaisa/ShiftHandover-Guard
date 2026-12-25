function Closure(props) {
  const id = props.params.id;
  const [incidents, setIncidents] = useState([]);
  const [inc, setInc] = useState(null);
  const [who, setWho] = useState('supervisor');
  const [msg, setMsg] = useState('');
  const [raw, setRaw] = useState('');
  useEffect(() => { api('/incidents').then(setIncidents).catch(e => setMsg(e.message)); }, []);
  useEffect(() => {
    setRaw('');
    if (!id) { setInc(null); return; }
    api('/incidents/' + id).then(setInc).catch(e => setMsg(e.message));
  }, [id]);
  const close = async () => {
    try {
      setMsg(''); setRaw('');
      setInc(await api(`/incidents/${inc.id}/transition`, {to_state:'CLOSED', actor: who, reason:'Closed after checklist review'}));
    } catch (e) {
      if (e.detail && e.detail.checklist) setInc({...inc, checklist: e.detail.checklist, reasons: e.detail.reasons || []});
      setRaw(JSON.stringify(e.detail === undefined ? e.message : e.detail, null, 2));
      setMsg(e.message);
    }
  };
  return html`<section>
    <h2>Closure</h2>
    <p role="alert">${msg}</p>
    <h3>Incidents</h3>
    ${incidents.length === 0 && html`<p>No incidents yet.</p>`}
    <ul>${incidents.map(i => html`<li key=${i.id}>
      <${StatusBadge} status=${i.status}/> <a href=${'#/closure/' + i.id}>Incident #${i.id}</a> — ${i.equipment_id}
    </li>`)}</ul>
    ${inc && html`<div>
      <h3>Incident #${inc.id} — ${inc.equipment_id}</h3>
      <p><${StatusBadge} status=${inc.status}/> ${inc.closed_by && html`closed by ${inc.closed_by}`}</p>
      <h4>Checklist</h4>
      <${Checklist} items=${inc.checklist || []}/>
      ${(inc.reasons || []).length > 0 && html`<div><h4>Blocking reasons</h4><ul>${inc.reasons.map((r, n) => html`<li key=${n}>${r}</li>`)}</ul></div>`}
      ${inc.status === 'READY_FOR_REVIEW' && html`<div>
        <p>All deterministic checks are satisfied. A reviewer must still close the incident.</p>
        <label>Reviewer<input value=${who} onChange=${e => setWho(e.target.value)}/></label>
        <button onClick=${close}>Close incident</button>
      </div>`}
      <h4>Transition history</h4>
      <ol>${(inc.history || []).map(t => html`<li key=${t.id}>${t.from_state} → ${t.to_state} by ${t.actor} (${t.actor_role})${t.reason ? ': ' + t.reason : ''}</li>`)}</ol>
      ${(inc.investigation_ids || []).length > 0 && html`<p>Investigations: ${(inc.investigation_ids || []).map(n => html`<a key=${n} href=${'#/run/' + n}>#${n}</a> `)}</p>`}
    </div>`}
    ${raw && html`<pre class="error">${raw}</pre>`}
  </section>`;
}
Pages.closure = Closure;
