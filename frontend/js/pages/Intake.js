const INTAKE_FIELDS = {
  equipment_id: {placeholder: 'e.g. STORAGE-A', hint: 'Required'},
  shift_name: {placeholder: 'e.g. Night shift', hint: 'Required'},
  outgoing_operator: {placeholder: 'Name of the outgoing operator', hint: 'Required'},
  incoming_operator: {placeholder: 'Name of the incoming operator', hint: 'Required'},
  incident_time: {placeholder: '2026-01-01T08:30:00Z', hint: 'Optional. ISO date/time.'},
  current_temperature: {placeholder: 'e.g. 4.2', hint: 'Optional. Between -80 and 80 °C.'},
  incident_duration_minutes: {placeholder: 'e.g. 15', hint: 'Optional. Whole minutes, 0 or more.'},
};

function Intake(props) {
  const [f, setF] = useState({equipment_id:'STORAGE-A', report:''});
  const [errors, setErrors] = useState({});
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState('');
  const [status, setStatus] = useState('');
  const input = k => e => {
    setF({...f, [k]: e.target.value});
    if (errors[k]) setErrors({...errors, [k]: ''});
  };
  const validate = () => {
    const errs = {};
    ['equipment_id', 'shift_name', 'outgoing_operator', 'incoming_operator'].forEach(k => {
      if (!(f[k] || '').trim()) errs[k] = 'This field is required.';
    });
    const report = f.report || '';
    if (!report.trim()) errs.report = 'Handover report is required.';
    else if (report.trim().length < 5) errs.report = 'Report must be at least 5 characters.';
    else if (report.length > 5000) errs.report = 'Report must be at most 5000 characters.';
    if (f.incident_time && isNaN(Date.parse(f.incident_time))) errs.incident_time = 'Enter a valid ISO date/time.';
    if (f.current_temperature !== undefined && f.current_temperature !== '') {
      const n = Number(f.current_temperature);
      if (!Number.isFinite(n) || n < -80 || n > 80) errs.current_temperature = 'Enter a number between -80 and 80.';
    }
    if (f.incident_duration_minutes !== undefined && f.incident_duration_minutes !== '') {
      const n = Number(f.incident_duration_minutes);
      if (!Number.isInteger(n) || n < 0) errs.incident_duration_minutes = 'Enter a whole number of 0 or more.';
    }
    return errs;
  };
  const submit = async () => {
    if (busy) return;
    const errs = validate();
    setErrors(errs);
    if (Object.keys(errs).length > 0) {
      setStatus('');
      setMsg('Please fix the highlighted fields.');
      return;
    }
    setBusy(true);
    setStatus('');
    try {
      setMsg('');
      const body = Object.fromEntries(Object.entries(f).filter(([, v]) => v !== ''));
      const h = await api('/handovers', body);
      setStatus(`Handover #${h.id} submitted. Starting investigation…`);
      const inv = await api(`/handovers/${h.id}/investigate`, {});
      props.navigate('/run/' + inv.id);
    } catch (e) {
      setStatus('');
      setMsg(e.message);
    } finally {
      setBusy(false);
    }
  };
  return html`<section>
    <${PageHeader}
      eyebrow="Intake"
      title="Submit handover"
      description="Record a shift handover incident so the system can investigate it, extract facts, and verify configured requirements against evidence."/>
    <${Card}>
      <p class="muted">A handover record contains equipment and shift details, the operators involved, optional incident context (time, temperature, duration), and a free-text handover report.</p>
      ${status && html`<${Banner} kind="ok" text=${status}/>`}
      ${msg && html`<${ErrorState} message=${msg}/>`}
      ${Object.entries(FIELDS).map(([k, label]) => {
        const cfg = INTAKE_FIELDS[k] || {};
        return html`<label key=${k}>
          ${label}
          <input value=${f[k] || ''} placeholder=${cfg.placeholder || ''} onChange=${input(k)} disabled=${busy}
            aria-invalid=${errors[k] ? 'true' : undefined}/>
          ${cfg.hint && html`<span class="field-hint">${cfg.hint}</span>`}
          ${errors[k] && html`<span class="field-error">${errors[k]}</span>`}
        </label>`;
      })}
      <label>
        Handover report
        <textarea rows="5" value=${f.report} placeholder="Describe the incident, what was observed, and what was done…"
          onChange=${input('report')} disabled=${busy} aria-invalid=${errors.report ? 'true' : undefined}/>
        <span class="field-hint">Required. 5–5000 characters. Text is treated as untrusted information.</span>
        ${errors.report && html`<span class="field-error">${errors.report}</span>`}
      </label>
      <div class="btn-row">
        <${PrimaryButton} disabled=${busy} onClick=${submit}>${busy ? 'Submitting and investigating…' : 'Submit and investigate'}</${PrimaryButton}>
      </div>
    </${Card}>
  </section>`;
}
Pages.intake = Intake;
