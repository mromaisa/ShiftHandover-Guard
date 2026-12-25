const STEP_MS = 1200;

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
  const cur = logs[Math.min(i, last)];
  return html`<div class="replay">
    ${n === 0 && html`<p>No tool calls recorded.</p>`}
    ${n > 0 && html`<div>
      <p class="controls">
        <button disabled=${i === 0} onClick=${() => jump(i - 1)}>Prev</button>
        ${playing
          ? html`<button onClick=${() => setPlaying(false)}>Pause</button>`
          : html`<button onClick=${() => { if (i >= last) setI(0); setPlaying(true); }}>Play</button>`}
        <button disabled=${i >= last} onClick=${() => jump(i + 1)}>Next</button>
        <span>Step ${Math.min(i, last) + 1} of ${n} (insert order)</span>
      </p>
      <p><code>${cur.tool_name}</code> <${StatusBadge} status=${cur.status}/></p>
      <h4>Arguments</h4>
      <pre>${JSON.stringify(cur.arguments, null, 2)}</pre>
      <h4>Result</h4>
      <pre>${JSON.stringify(cur.result, null, 2)}</pre>
      <h4>All steps</h4>
      <ol>${logs.map((l, idx) => html`<li key=${l.id} class=${idx === i ? 'cur' : ''}>
        <a href="#" onClick=${e => { e.preventDefault(); jump(idx); }}><code>${l.tool_name}</code></a>
        <${StatusBadge} status=${l.status}/>
      </li>`)}</ol>
    </div>`}
  </div>`;
}
