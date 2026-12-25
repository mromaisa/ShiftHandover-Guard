function Verification(props) {
  const id = props.params.id;
  const [items, setItems] = useState(null);
  const [msg, setMsg] = useState('');
  useEffect(() => {
    api(`/investigations/${id}/verification`).then(setItems).catch(e => setMsg(e.message));
  }, [id]);
  return html`<section>
    <h2>Verification — investigation #${id}</h2>
    <p>Deterministic SOP checks with evidence references.</p>
    ${items && items.length > 0 && html`<${Checklist} items=${items}/>`}
    ${items && items.length === 0 && html`<p>No verification results recorded yet.</p>`}
    <p role="alert">${msg}</p>
  </section>`;
}
Pages.verification = Verification;
