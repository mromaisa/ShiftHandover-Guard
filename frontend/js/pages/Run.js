function Run(props) {
  const id = props.params.id;
  const [inv, setInv] = useState(null);
  const [logs, setLogs] = useState([]);
  const [incident, setIncident] = useState(null);
  const [msg, setMsg] = useState('');
  useEffect(() => {
    let live = true, timer = null;
    const load = async () => {
      try {
        const d = await api('/investigations/' + id);
        if (!live) return;
        setInv(d);
        const l = await api(`/investigations/${id}/logs`);
        if (!live) return;
        setLogs(l);
        if (d.status === 'RUNNING') timer = setTimeout(load, 1500);
      } catch (e) {
        if (live) setMsg(e.message);
      }
    };
    load();
    return () => { live = false; if (timer) clearTimeout(timer); };
  }, [id]);
  useEffect(() => {
    const incidentId = inv && inv.incident_id;
    if (!incidentId) { setIncident(null); return undefined; }
    let live = true;
    api('/incidents/' + incidentId)
      .then(d => { if (live) setIncident(d); })
      .catch(() => { if (live) setIncident(null); });
    return () => { live = false; };
  }, [inv && inv.incident_id]);

  const findings = inv ? (inv.findings || []) : [];
  const verification = inv ? (inv.verification || []) : [];
  const proposals = inv ? (inv.proposals || []) : [];
  const factsDone = findings.length > 0;
  const verificationDone = verification.length > 0;
  const reviewPending = proposals.some(p => p.status === 'PENDING_APPROVAL' || p.status === 'APPROVED');
  const reviewDone = proposals.length > 0 && !reviewPending;
  const closureDone = !!(incident && incident.status === 'CLOSED');
  let activeStep = null;
  if (inv) {
    if (!factsDone) activeStep = 'facts';
    else if (!verificationDone) activeStep = 'verification';
    else if (reviewPending) activeStep = 'review';
    else if (incident && !closureDone) activeStep = 'closure';
  }
  const step = (key, label, href, completed) => ({
    key, label, href, completed,
    active: activeStep === key && !completed,
  });
  const steps = inv ? [
    step('facts', 'Facts', '#/facts/' + id, factsDone),
    step('verification', 'Verification', '#/verification/' + id, verificationDone),
    step('review', 'Review', '#/review/' + id, reviewDone),
    step('closure', 'Closure', inv.incident_id ? '#/closure/' + inv.incident_id : null, closureDone),
  ] : [];

  return html`<section>
    <${PageHeader}
      eyebrow="Investigation run"
      title=${'Investigation #' + id}
      description=${inv
        ? (inv.summary || (inv.status === 'RUNNING' ? 'Investigation is running — evidence and verification results will appear as the run completes.' : 'No summary available.'))
        : 'Loading investigation…'}
      actions=${inv && html`<${StatusBadge} status=${inv.status}/>`}/>
    ${msg && html`<${ErrorState} message=${msg}/>`}
    ${!inv && !msg && html`<${LoadingState} text="Loading investigation…"/>`}
    ${inv && html`<div>
      <${ProgressIndicator} steps=${steps}/>
      <${Card}>
        <div class="evidence-card-head">
          <div class="evidence-meta">
            <span>Handover #${inv.handover_id}</span>
            ${inv.incident_id
              ? html`<a href=${'#/closure/' + inv.incident_id}>Incident #${inv.incident_id}</a>`
              : html`<span>No linked incident</span>`}
          </div>
          ${incident && html`<span class="muted">Incident status: <${StatusBadge} status=${incident.status}/></span>`}
        </div>
        ${inv.error_message && html`<div class="error">${inv.error_message}</div>`}
        <div class="links">
          <a href=${'#/facts/' + id}>Facts</a>
          <a href=${'#/verification/' + id}>Verification</a>
          <a href=${'#/review/' + id}>Review</a>
          ${inv.incident_id && html`<a href=${'#/closure/' + inv.incident_id}>Closure</a>`}
        </div>
      </${Card}>
      <${SectionHeader} title="Agent run replay" description="Recorded tool activity in execution order; no timestamps are stored."/>
      ${inv.status === 'RUNNING' && html`<${LoadingState} text=${`Investigation is running — ${logs.length} tool call(s) so far. Replay starts when it finishes.`}/>`}
      ${inv.status !== 'RUNNING' && html`<${Card}><${Replay} key=${id} logs=${logs}/></${Card}>`}
    </div>`}
  </section>`;
}
Pages.run = Run;
