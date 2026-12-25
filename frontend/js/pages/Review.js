function Review(props) {
  const id = props.params.id;
  const [inv, setInv] = useState(null);
  const [proposals, setProposals] = useState([]);
  const [verification, setVerification] = useState([]);
  const [evidence, setEvidence] = useState([]);
  const [who, setWho] = useState('supervisor');
  const [msg, setMsg] = useState('');
  const [loadError, setLoadError] = useState('');
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(null);

  useEffect(() => {
    let live = true;
    setLoading(true);
    setLoadError('');
    Promise.all([
      api('/investigations/' + id),
      api(`/investigations/${id}/proposals`),
      api(`/investigations/${id}/verification`),
      api(`/investigations/${id}/evidence`),
    ]).then(([d, p, v, e]) => {
      if (!live) return;
      setInv(d);
      setProposals(p);
      setVerification(v);
      setEvidence(e);
    }).catch(e => {
      if (live) setLoadError(e.message);
    }).finally(() => {
      if (live) setLoading(false);
    });
    return () => { live = false; };
  }, [id]);

  const load = () => api(`/investigations/${id}/proposals`).then(setProposals);
  const act = (p, verb) => async () => {
    if (busy) return;
    if (!who.trim()) {
      setMsg('Reviewer name is required.');
      return;
    }
    const key = p.id + ':' + verb;
    setBusy(key);
    try {
      setMsg('');
      await api(`/actions/${p.id}/${verb}`, {reviewer: who, title: p.title, description: p.description});
      await load();
    } catch (e) {
      setMsg(e.message);
    } finally {
      setBusy(null);
    }
  };
  const edit = (p, key, value) => setProposals(proposals.map(x => x.id === p.id ? {...x, [key]: value} : x));
  const proposalSubtitle = p => {
    if (p.status === 'PENDING_APPROVAL') return 'AI proposal — pending human review. No action has been approved.';
    if (p.status === 'APPROVED') return 'Approved by reviewer — execution pending. Task creation is a separate human step.';
    if (p.status === 'EXECUTED') return 'Approved and executed by reviewer.';
    if (p.status === 'REJECTED') return 'Rejected by reviewer — no action will be executed.';
    return 'AI proposal';
  };

  return html`<section>
    <${PageHeader}
      eyebrow="Human review"
      title=${'Review — investigation #' + id}
      description="Review investigation evidence and verification results. AI proposals require a human decision; the model cannot approve, execute or close incidents."/>
    ${loadError && html`<${ErrorState} message=${loadError}/>`}
    ${msg && html`<${ErrorState} message=${msg}/>`}
    ${loading && html`<${LoadingState} text="Loading review details…"/>`}
    ${!loading && !loadError && html`<div>
      <${SectionHeader} title="Investigation summary"/>
      <${Card}>
        ${inv ? html`<div>
          <p>${inv.summary || 'No summary available.'}</p>
          <div class="evidence-meta">
            <span>Investigation #${inv.id}</span>
            <${StatusBadge} status=${inv.status}/>
            <span>Handover #${inv.handover_id}</span>
            ${inv.incident_id && html`<a href=${'#/closure/' + inv.incident_id}>Incident #${inv.incident_id}</a>`}
          </div>
          ${inv.error_message && html`<div class="error">${inv.error_message}</div>`}
        </div>` : html`<p class="muted">Investigation summary unavailable.</p>`}
      </${Card}>

      <${SectionHeader} title="Reviewer"/>
      <${Card} title="Reviewer decision" subtitle="Prototype note: reviewer names are checked against the server allowlist; this is not authentication.">
        <label>Reviewer name
          <input value=${who} onChange=${e => setWho(e.target.value)} placeholder="e.g. supervisor" disabled=${!!busy}/>
          <span class="field-hint">Required for approve/reject and task execution.</span>
        </label>
      </${Card}>

      <${SectionHeader} title="Proposed follow-up actions"
        description="AI proposals are recommendations only. Approval is a human step and execution is separate."/>
      ${proposals.length === 0
        ? html`<${EmptyState} title="No proposed actions" message="This investigation did not produce any action proposals."/>`
        : proposals.map(p => {
            const editable = p.status === 'PENDING_APPROVAL' && !busy;
            return html`<${Card} key=${p.id}
              title=${`Proposal #${p.id}`}
              subtitle=${proposalSubtitle(p)}
              actions=${html`<${StatusBadge} status=${p.status}/>`}>
              <div class="evidence-meta"><code>${p.action_type}</code></div>
              <label>Proposed title
                <input value=${p.title} onChange=${e => edit(p, 'title', e.target.value)} disabled=${!editable}/>
              </label>
              <label>Proposed description
                <textarea rows="3" value=${p.description} onChange=${e => edit(p, 'description', e.target.value)} disabled=${!editable}/>
              </label>
              ${p.status === 'PENDING_APPROVAL' && html`<p class="field-hint">Title and description may be refined before the human decision.</p>
                <div class="btn-row">
                  <${PrimaryButton} disabled=${!!busy} onClick=${act(p, 'approve')}>${busy === p.id + ':approve' ? 'Approving…' : 'Approve'}</${PrimaryButton}>
                  <${SecondaryButton} className="danger" disabled=${!!busy} onClick=${act(p, 'reject')}>${busy === p.id + ':reject' ? 'Rejecting…' : 'Reject'}</${SecondaryButton}>
                </div>`}
              ${p.status === 'APPROVED' && html`<div class="btn-row">
                <${PrimaryButton} disabled=${!!busy} onClick=${act(p, 'execute')}>${busy === p.id + ':execute' ? 'Creating task…' : 'Create task'}</${PrimaryButton}>
              </div>`}
              ${p.reviewed_by && html`<p class="muted">Reviewed by ${p.reviewed_by}${p.reviewed_at ? ' at ' + p.reviewed_at : ''}.</p>`}
              ${p.execution_result && html`<p>Created task #${p.execution_result.task_id}.</p>`}
            </${Card}>`;
          })}

      <${SectionHeader} title="Verification results" description="Deterministic requirements for this investigation."
        actions=${html`<a class="context-chip" href=${'#/verification/' + id}>Open verification page</a>`}/>
      ${verification.length > 0
        ? html`<${Card}><${Checklist} items=${verification}/></${Card}>`
        : html`<${EmptyState} title="No verification results" message="Verification results are not available yet."/>`}

      <${SectionHeader} title="Supporting evidence" description="Evidence records recorded for this investigation."/>
      ${evidence.length === 0
        ? html`<${EmptyState} title="No evidence recorded" message="No evidence rows are available for this investigation."/>`
        : evidence.map(e => {
            const p = evidenceProvenance(e);
            return html`<${EvidenceCard} key=${e.id}
              title=${`#${e.id} ${e.type}`}
              provenance=${[p]}
              meta=${[`Source: ${e.source}`, html`<${StatusBadge} status=${e.verification_status}/>`, `Observed: ${e.observed_at}`]}>
              <details>
                <summary>View content JSON</summary>
                <pre>${JSON.stringify(e.content, null, 2)}</pre>
              </details>
            </${EvidenceCard}>`;
          })}
    </div>`}
  </section>`;
}
Pages.review = Review;
