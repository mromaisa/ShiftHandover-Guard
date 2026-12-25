function Scenarios(props) {
  const [scenarios, setScenarios] = useState([]);
  const [msg, setMsg] = useState('');
  useEffect(() => { api('/scenarios').then(setScenarios).catch(e => setMsg(e.message)); }, []);
  const start = handoverId => async () => {
    try {
      setMsg('');
      const inv = await api(`/handovers/${handoverId}/investigate`, {});
      props.navigate('/run/' + inv.id);
    } catch (e) { setMsg(e.message); }
  };
  return html`<section>
    <h2>Seeded scenarios</h2>
    <p>All scenario data is fictional and simulated. Start an investigation, then review the checklist.</p>
    <ul>${scenarios.map(s => html`<li key=${s.key}><strong>${s.title}</strong> (${s.equipment_id}) — ${s.description}
      ${s.handover_id && html`<button onClick=${start(s.handover_id)}>Investigate</button>`}
    </li>`)}</ul>
    <p role="alert">${msg}</p>
  </section>`;
}
Pages.demos = Scenarios;
