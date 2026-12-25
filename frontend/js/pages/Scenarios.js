function Scenarios(props) {
  const [scenarios, setScenarios] = useState([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState('');
  const [msg, setMsg] = useState('');
  const [busy, setBusy] = useState(null);

  useEffect(() => {
    let live = true;
    setLoading(true);
    setLoadError('');
    api('/scenarios')
      .then(d => { if (live) setScenarios(d); })
      .catch(e => { if (live) setLoadError(e.message); })
      .finally(() => { if (live) setLoading(false); });
    return () => { live = false; };
  }, []);

  const start = s => async () => {
    if (busy || !s.handover_id) return;
    setBusy(s.key);
    try {
      setMsg('');
      const inv = await api(`/handovers/${s.handover_id}/investigate`, {});
      props.navigate('/run/' + inv.id);
    } catch (e) {
      setMsg(e.message);
    } finally {
      setBusy(null);
    }
  };

  return html`<section>
    <${PageHeader}
      eyebrow="Demos"
      title="Seeded demo scenarios"
      description="Four fictional, simulated scenarios for exploring the investigation, deterministic verification and reviewer-controlled closure workflow."/>
    ${loadError && html`<${ErrorState} message=${loadError}/>`}
    ${msg && html`<${ErrorState} message=${msg}/>`}
    ${loading && html`<${LoadingState} text="Loading demo scenarios…"/>`}
    ${!loading && !loadError && scenarios.length === 0 && html`<${EmptyState}
      title="No demo scenarios available"
      message="The backend did not return any seeded scenarios."/>`}
    ${!loading && !loadError && scenarios.length > 0 && html`<div>
      <${Banner} kind="warn" text="All scenario handover, monitoring and inspection records are fictional and simulated. They are clearly labelled wherever they appear."/>
      <div class="scenario-grid">
        ${scenarios.map(s => html`<${Card} key=${s.key}
          className="scenario-card"
          title=${s.title}
          subtitle=${`Equipment ${s.equipment_id}`}
          actions=${s.simulated && html`<span class="provenance-chip simulated">Simulated</span>`}>
          <p>${s.description}</p>
          <div class="evidence-meta">
            <span>Scenario key: <code>${s.key}</code></span>
            ${s.handover_id
              ? html`<span>Seeded handover #${s.handover_id}</span>`
              : html`<span>Handover not seeded</span>`}
          </div>
          <div class="scenario-actions">
            <${PrimaryButton}
              disabled=${!s.handover_id || busy === s.key}
              busy=${busy === s.key}
              ariaLabel=${'Investigate simulated scenario: ' + s.title}
              onClick=${start(s)}>
              ${busy === s.key ? 'Starting…' : 'Investigate'}
            </${PrimaryButton}>
            <span class="field-hint">Fictional / simulated data</span>
          </div>
        </${Card}>`)}
      </div>
    </div>`}
  </section>`;
}
Pages.demos = Scenarios;
