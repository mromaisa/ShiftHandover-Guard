function findingTitle(f) {
  if (f.category === 'verification' && f.evidence && f.evidence.requirement) {
    return CHECKS[f.evidence.requirement] || f.evidence.requirement;
  }
  if (f.category === 'validation') return 'Temperature validation';
  if (f.category === 'unresolved_task') return 'Unresolved task';
  if (f.category === 'missing_information') return 'Missing information item';
  if (f.category === 'extracted_fact') return 'Extracted fact';
  if (f.category === 'sop_evidence') return 'SOP evidence passage';
  if (f.category === 'uncertainty') return 'Uncertainty noted';
  return LABELS[f.category] || f.category;
}

function findingProvenance(f) {
  const ev = f.evidence || {};
  if (f.category === 'verification') return {label: 'Deterministic verification engine', kind: 'retrieved'};
  if (f.category === 'validation') return {label: 'Deterministic rule check', kind: 'retrieved'};
  if (f.category === 'sop_evidence') return {label: 'SOP reference', kind: 'retrieved'};
  if (f.category === 'extracted_fact' || f.category === 'uncertainty') {
    return {label: ev.source === 'model' ? 'AI model output' : 'AI reading of report', kind: 'reported'};
  }
  if (ev.source) return {label: 'Tool result', kind: 'retrieved'};
  return null;
}

function Facts(props) {
  const id = props.params.id;
  const [findings, setFindings] = useState([]);
  const [evidence, setEvidence] = useState([]);
  const [loading, setLoading] = useState(true);
  const [msg, setMsg] = useState('');
  useEffect(() => {
    let live = true;
    setLoading(true);
    setMsg('');
    Promise.all([
      api(`/investigations/${id}/findings`),
      api(`/investigations/${id}/evidence`),
    ]).then(([f, e]) => {
      if (!live) return;
      setFindings(f);
      setEvidence(e);
    }).catch(e => {
      if (live) setMsg(e.message);
    }).finally(() => {
      if (live) setLoading(false);
    });
    return () => { live = false; };
  }, [id]);

  const categories = [...Object.keys(LABELS), ...Array.from(new Set(findings.map(f => f.category))).filter(c => !LABELS[c])];

  return html`<section>
    <${PageHeader}
      eyebrow="Facts"
      title=${'Facts — investigation #' + id}
      description="Findings and evidence for this investigation. Evidence provenance is shown on each record and simulated records are clearly labelled."/>
    ${msg && html`<${ErrorState} message=${msg}/>`}
    ${loading && html`<${LoadingState} text="Loading findings and evidence…"/>`}
    ${!loading && !msg && html`<div>
      <${SectionHeader} title="Findings" description="Grouped by category, as recorded by the investigation."/>
      ${findings.length === 0
        ? html`<${EmptyState} title="No findings recorded" message="Findings will appear here once the investigation run completes."/>`
        : categories.map(cat => {
            const list = findings.filter(x => x.category === cat);
            if (list.length === 0) return null;
            return html`<div key=${cat}>
              <${SectionHeader} title=${LABELS[cat] || cat}/>
              ${list.map(f => {
                const ev = f.evidence || {};
                const prov = findingProvenance(f);
                const meta = [
                  ...(f.severity ? [`Severity: ${f.severity}`] : []),
                  ...(Array.isArray(ev.evidence_ids) && ev.evidence_ids.length > 0
                    ? [`Related evidence: #${ev.evidence_ids.join(', #')}`]
                    : []),
                ];
                return html`<${EvidenceCard} key=${f.id}
                  category=${LABELS[f.category] || f.category}
                  title=${findingTitle(f)}
                  description=${f.description}
                  sopReference=${f.sop_reference}
                  provenance=${prov ? [prov] : []}
                  meta=${meta}>
                  ${f.category === 'verification' && ev.status && html`<div class="evidence-meta">
                    <span>Requirement status:</span> <${StatusBadge} status=${ev.status}/>
                  </div>`}
                </${EvidenceCard}>`;
              })}
            </div>`;
          })}
      <${SectionHeader} title="Evidence" description="Source records used for verification. Provenance classification is shown on each record."/>
      <div class="evidence-meta">
        <span class="provenance-chip reported">Reported information</span>
        <span class="provenance-chip retrieved">Retrieved records</span>
        <span class="provenance-chip simulated">Simulated records</span>
        <span class="provenance-chip human">Human-confirmed</span>
      </div>
      ${evidence.length === 0
        ? html`<${EmptyState} title="No evidence recorded" message="Evidence rows will appear here once the investigation run records them."/>`
        : evidence.map(e => {
            const p = evidenceProvenance(e);
            const meta = [
              `Source: ${e.source}`,
              html`<${StatusBadge} status=${e.verification_status}/>`,
              `Observed: ${e.observed_at}`,
              ...(e.sop_version ? [`SOP version: ${e.sop_version}`] : []),
            ];
            return html`<${EvidenceCard} key=${e.id}
              title=${`#${e.id} ${e.type}`}
              provenance=${[p]}
              meta=${meta}>
              <details>
                <summary>View content JSON</summary>
                <pre>${JSON.stringify(e.content, null, 2)}</pre>
              </details>
            </${EvidenceCard}>`;
          })}
    </div>`}
  </section>`;
}
Pages.facts = Facts;
