function demoModeActive(health) {
  return !!(health && health.mode === 'offline');
}

function DemoModeIndicator(props) {
  if (!demoModeActive(props.health)) return null;
  return html`<span class="demo-mode" title="Offline rule-based mode with fictional, simulated demo data">Demo Mode</span>`;
}

function DemoModeBanner(props) {
  if (!demoModeActive(props.health)) return null;
  return html`<div class="demo-banner" role="note" aria-label="Demo Mode">
    <div class="demo-banner-head">
      <span class="demo-mode">Demo Mode</span>
      <strong>Offline rule-based mode with fictional, simulated demo data</strong>
    </div>
    <p class="muted">Monitoring and inspection records are simulated. The AI never approves, executes or closes incidents; verification is deterministic and closure is reviewer-controlled.</p>
  </div>`;
}
