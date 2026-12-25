function Verification(props) {
  const id = props.params.id;
  const [items, setItems] = useState(null);
  const [loading, setLoading] = useState(true);
  const [msg, setMsg] = useState('');
  useEffect(() => {
    let live = true;
    setLoading(true);
    setMsg('');
    api(`/investigations/${id}/verification`)
      .then(d => { if (live) setItems(d); })
      .catch(e => { if (live) setMsg(e.message); })
      .finally(() => { if (live) setLoading(false); });
    return () => { live = false; };
  }, [id]);

  const satisfied = (items || []).filter(x => x.status === 'SATISFIED').length;
  const missing = (items || []).filter(x => x.status === 'MISSING').length;
  const failed = (items || []).filter(x => x.status === 'FAILED').length;
  const unresolved = (items || []).some(x => x.status !== 'SATISFIED');
  const overallKind = failed > 0 ? 'bad' : (missing > 0 || unresolved) ? 'warn' : 'ok';
  const overallText = unresolved
    ? `Verification not fully satisfied: ${satisfied} of ${(items || []).length} requirements SATISFIED, ${missing} MISSING, ${failed} FAILED. Unresolved requirements must not be treated as passed.`
    : `All ${(items || []).length} requirements are SATISFIED. Human review is still required before incident closure.`;

  return html`<section>
    <${PageHeader}
      eyebrow="Verification"
      title=${'Verification — investigation #' + id}
      description="Deterministic SOP checks with evidence references. Results come from the application engine, not the model."/>
    ${msg && html`<${ErrorState} message=${msg}/>`}
    ${loading && html`<${LoadingState} text="Loading verification results…"/>`}
    ${!loading && !msg && items && items.length > 0 && html`<div>
      <${Banner} kind=${overallKind} text=${overallText}/>
      <${Card}>
        <${SectionHeader} title="Requirements" description="Each requirement is evaluated against stored evidence."
          actions=${html`<a class="context-chip" href=${'#/facts/' + id}>View evidence</a>`}/>
        <${Checklist} items=${items}/>
      </${Card}>
    </div>`}
    ${!loading && !msg && items && items.length === 0 && html`<${EmptyState}
      title="No verification results recorded yet"
      message="Verification runs as part of the investigation. Results will appear here once the run completes."/>`}
  </section>`;
}
Pages.verification = Verification;
