const STEP_MS = 1200;

function replayJson(value) {
  return JSON.stringify(value === undefined ? null : value, null, 2);
}

function Replay(props) {
  const logs = props.logs || [];
  const [i, setI] = useState(0);
  const [playing, setPlaying] = useState(false);
  const n = logs.length;
  const last = Math.max(0, n - 1);
  useEffect(() => {
    if (!playing || n === 0) return undefined;
    if (i >= last) {
      setPlaying(false);
      return undefined;
    }
    const t = setTimeout(() => setI(i + 1), STEP_MS);
    return () => clearTimeout(t);
  }, [playing, i, n]);
  const jump = idx => { setPlaying(false); setI(idx); };
  const curIndex = Math.min(i, last);
  if (n === 0) {
    return html`<div class="replay">
      <${EmptyState} title="No tool calls recorded" message="This investigation has no stored tool log rows."/>
    </div>`;
  }
  return html`<div class="replay">
    <div class="controls">
      <${SecondaryButton} disabled=${curIndex === 0} onClick=${() => jump(curIndex - 1)}>Prev</${SecondaryButton}>
      ${playing
        ? html`<${SecondaryButton} onClick=${() => setPlaying(false)}>Pause</${SecondaryButton}>`
        : html`<${PrimaryButton} onClick=${() => { if (curIndex >= last) setI(0); setPlaying(true); }}>Play</${PrimaryButton}>`}
      <${SecondaryButton} disabled=${curIndex >= last} onClick=${() => jump(curIndex + 1)}>Next</${SecondaryButton}>
      <span>Step ${curIndex + 1} of ${n} · execution order</span>
    </div>
    <ol class="timeline" aria-label="Tool execution timeline">${logs.map((l, idx) => {
      const current = idx === curIndex;
      return html`<li key=${l.id} class=${'timeline-item' + (current ? ' current' : '')}
        aria-current=${current ? 'step' : undefined}>
        <span class="timeline-order" title=${'Execution order ' + (idx + 1)}>${idx + 1}</span>
        <div class="timeline-body">
          <div class="timeline-head">
            <a href="#" onClick=${e => { e.preventDefault(); jump(idx); }}><code>${l.tool_name}</code></a>
            <${StatusBadge} status=${l.status}/>
            ${current && html`<span class="muted">current step</span>`}
          </div>
          ${current && html`<div class="timeline-details">
            <h4>Arguments</h4>
            <pre>${replayJson(l.arguments)}</pre>
            <h4>Result</h4>
            <pre>${replayJson(l.result)}</pre>
          </div>`}
        </div>
      </li>`;
    })}</ol>
  </div>`;
}
