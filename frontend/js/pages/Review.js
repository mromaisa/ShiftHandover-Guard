function Review(props) {
  const id = props.params.id;
  const [proposals, setProposals] = useState([]);
  const [who, setWho] = useState('supervisor');
  const [msg, setMsg] = useState('');
  const load = () => api(`/investigations/${id}/proposals`).then(setProposals).catch(e => setMsg(e.message));
  useEffect(() => { load(); }, [id]);
  const act = (p, verb) => async () => {
    try {
      setMsg('');
      await api(`/actions/${p.id}/${verb}`, {reviewer: who, title: p.title, description: p.description});
      await load();
    } catch (e) { setMsg(e.message); }
  };
  const edit = (p, key, value) => setProposals(proposals.map(x => x.id === p.id ? {...x, [key]: value} : x));
  return html`<section>
    <h2>Review — investigation #${id}</h2>
    <label>Reviewer<input value=${who} onChange=${e => setWho(e.target.value)}/></label>
    ${proposals.length === 0 && html`<p>No proposed actions.</p>`}
    ${proposals.map(p => html`<article key=${p.id}>
      <${StatusBadge} status=${p.status}/> <code>${p.action_type}</code>
      <input value=${p.title} onChange=${e => edit(p, 'title', e.target.value)}/>
      <textarea value=${p.description} onChange=${e => edit(p, 'description', e.target.value)}/>
      <div>
        ${p.status === 'PENDING_APPROVAL' && html`<button onClick=${act(p, 'approve')}>Approve</button> <button onClick=${act(p, 'reject')}>Reject</button>`}
        ${p.status === 'APPROVED' && html`<button onClick=${act(p, 'execute')}>Create task</button>`}
        ${p.reviewed_by && html`<small>reviewed by ${p.reviewed_by}</small>`}
        ${p.execution_result && html`<div>Created task #${p.execution_result.task_id}</div>`}
      </div>
    </article>`)}
    <p role="alert">${msg}</p>
  </section>`;
}
Pages.review = Review;
