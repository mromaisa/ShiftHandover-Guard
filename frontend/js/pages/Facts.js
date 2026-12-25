function Facts(props) {
  const id = props.params.id;
  const [findings, setFindings] = useState([]);
  const [evidence, setEvidence] = useState([]);
  const [msg, setMsg] = useState('');
  useEffect(() => {
    api(`/investigations/${id}/findings`).then(setFindings).catch(e => setMsg(e.message));
    api(`/investigations/${id}/evidence`).then(setEvidence).catch(e => setMsg(e.message));
  }, [id]);
  return html`<section>
    <h2>Facts — investigation #${id}</h2>
    <p role="alert">${msg}</p>
    ${Object.entries(LABELS).map(([k, label]) => {
      const list = findings.filter(x => x.category === k);
      return list.length > 0 && html`<div key=${k}><h3>${label}</h3>
        ${list.map(x => html`<article key=${x.id}>${x.description}${x.sop_reference && html` <small>(${x.sop_reference})</small>`}</article>`)}
      </div>`;
    })}
    <h3>Evidence</h3>
    ${evidence.length === 0 && html`<p>No evidence recorded.</p>`}
    <ul>${evidence.map(e => html`<li key=${e.id}>
      <strong>#${e.id} ${e.type}</strong> (source: ${e.source}, <${StatusBadge} status=${e.verification_status}/>, observed ${e.observed_at})
      <details><summary>content</summary><pre>${JSON.stringify(e.content, null, 2)}</pre></details>
    </li>`)}</ul>
  </section>`;
}
Pages.facts = Facts;
