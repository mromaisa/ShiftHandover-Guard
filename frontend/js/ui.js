const BADGE_KIND = {SATISFIED:'ok', OK:'ok', PASS:'ok', VERIFIED:'ok', COMPLETED:'ok', CLOSED:'ok', EXECUTED:'ok', APPROVED:'ok', READY_FOR_REVIEW:'warn', MISSING:'warn', PENDING_APPROVAL:'warn', INVESTIGATING:'warn', REPORTED:'warn', SUBMITTED:'warn', OPEN:'warn', BLOCKED:'bad', FAILED:'bad', REJECTED:'bad', INCOMPLETE:'bad', ALARM:'bad'};
const NAV = [['Overview', '#/', 'overview'], ['Intake', '#/intake', 'intake'], ['Demos', '#/demos', 'demos']];
const NAV_ICONS = {
  overview: html`<svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/></svg>`,
  intake: html`<svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg>`,
  demos: html`<svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M8 5l11 7-11 7V5z"/></svg>`,
};

function StatusBadge(props) {
  const cls = BADGE_KIND[props.status] || '';
  return html`<span class=${'badge ' + cls}>${props.status}</span>`;
}

function Banner(props) {
  return html`<p class=${'banner ' + (props.kind || 'info')}>${props.text}</p>`;
}

function Card(props) {
  const hasHead = props.title || props.subtitle || props.actions;
  return html`<div class=${'card ' + (props.className || '')}>
    ${hasHead && html`<div class="card-header">
      <div>
        ${props.title && html`<h3>${props.title}</h3>`}
        ${props.subtitle && html`<p class="muted">${props.subtitle}</p>`}
      </div>
      ${props.actions && html`<div class="btn-row">${props.actions}</div>`}
    </div>`}
    <div class="card-body">${props.children}</div>
  </div>`;
}

function PrimaryButton(props) {
  return html`<button class=${'primary ' + (props.className || '')} type=${props.type || 'button'} disabled=${props.disabled} onClick=${props.onClick}>${props.children}</button>`;
}

function SecondaryButton(props) {
  return html`<button class=${'secondary ' + (props.className || '')} type=${props.type || 'button'} disabled=${props.disabled} onClick=${props.onClick}>${props.children}</button>`;
}

function SectionHeader(props) {
  return html`<div class=${'section-header ' + (props.className || '')}>
    <div>
      ${props.title && html`<h3>${props.title}</h3>`}
      ${props.description && html`<p>${props.description}</p>`}
    </div>
    ${props.actions && html`<div class="btn-row">${props.actions}</div>`}
  </div>`;
}

function PageHeader(props) {
  return html`<div class=${'page-header ' + (props.className || '')}>
    <div>
      ${props.eyebrow && html`<span class="eyebrow">${props.eyebrow}</span>`}
      <h2>${props.title}</h2>
      ${props.description && html`<p class="page-desc">${props.description}</p>`}
    </div>
    ${props.actions && html`<div class="btn-row">${props.actions}</div>`}
  </div>`;
}

function MetricCard(props) {
  return html`<div class=${'metric-card ' + (props.accent ? 'accent ' : '') + (props.className || '')}>
    <div class="metric-label">${props.label}</div>
    <div class="metric-value">${props.value}</div>
    ${props.hint && html`<div class="metric-hint">${props.hint}</div>`}
  </div>`;
}

function EmptyState(props) {
  return html`<div class=${'empty-state ' + (props.className || '')}>
    ${props.title && html`<h4>${props.title}</h4>`}
    ${props.children || (props.message && html`<p class="muted">${props.message}</p>`)}
  </div>`;
}

function LoadingState(props) {
  return html`<div class="loading-state" role="status">${props.children || props.text || 'Loading…'}</div>`;
}

function ErrorState(props) {
  return html`<div class="error-state" role="alert">${props.children || props.message || 'Something went wrong.'}</div>`;
}

function ProgressIndicator(props) {
  const steps = props.steps || [];
  return html`<ol class=${'stepper ' + (props.className || '')}>${steps.map((s, i) => {
    const state = s.state || (s.completed ? 'completed' : s.active ? 'active' : '');
    const body = html`<${React.Fragment}>
      <span class="step-index">${s.completed ? '✓' : i + 1}</span>
      <span>${s.label}</span>
      <//>`;
    return html`<li key=${s.key || s.label || i} class=${'stepper-step ' + state}>
      ${s.href ? html`<a href=${s.href}>${body}</a>` : body}
    </li>`;
  })}</ol>`;
}

function EvidenceCard(props) {
  const provenance = props.provenance || [];
  return html`<article class=${'evidence-card ' + (props.className || '')}>
    <div class="evidence-card-head">
      <div>
        ${props.category && html`<span class="eyebrow">${props.category}</span>`}
        ${props.title && html`<h4>${props.title}</h4>`}
      </div>
      ${provenance.length > 0 && html`<div class="evidence-meta">${provenance.map((p, i) => {
        const chip = typeof p === 'string' ? {label: p} : p;
        return html`<span key=${i} class=${'provenance-chip ' + (chip.kind || '')}>${chip.label}</span>`;
      })}</div>`}
    </div>
    ${props.meta && props.meta.length > 0 && html`<div class="evidence-meta">${props.meta.map((m, i) => html`<span key=${i}>${m}</span>`)}</div>`}
    ${props.description && html`<p>${props.description}</p>`}
    ${props.sopReference && html`<p><small>Reference: ${props.sopReference}</small></p>`}
    ${props.children}
  </article>`;
}

function evidenceProvenance(e) {
  const content = (e && e.content) || {};
  const status = ((e && e.verification_status) || '').toUpperCase();
  const source = (e && e.source) || '';
  const type = (e && e.type) || '';
  if (content.simulated === true || status === 'SIMULATED') {
    return {label: 'Simulated record', kind: 'simulated'};
  }
  if (source === 'operator_report' || type === 'handover_report' || type.startsWith('reported_')) {
    return {label: 'Reported information', kind: 'reported'};
  }
  if (source === 'human' || source === 'reviewer' || status.includes('HUMAN') || status.includes('CONFIRMED')) {
    return {label: 'Human-confirmed', kind: 'human'};
  }
  if (source === 'sop') return {label: 'Retrieved SOP reference', kind: 'retrieved'};
  if (status === 'VERIFIED') return {label: 'Verified record', kind: 'retrieved'};
  if (source === 'monitoring' || source === 'inspection') return {label: 'Retrieved record', kind: 'retrieved'};
  return {label: 'Retrieved / other evidence', kind: 'retrieved'};
}

function ChecklistItem(props) {
  const item = props.item || props;
  const status = item.status || 'MISSING';
  const kind = String(status).toLowerCase();
  const label = props.title || (item.requirement && CHECKS[item.requirement]) || item.requirement || item.title || '';
  return html`<li class=${'checklist-item ' + kind}>
    <div class="checklist-row">
      <${StatusBadge} status=${status}/>
      <strong>${label}</strong>
    </div>
    ${item.detail && html`<div class="checklist-detail">${item.detail}</div>`}
    ${item.evidence_ids && item.evidence_ids.length > 0 && html`<div class="checklist-detail">Evidence: <span class="mono">${item.evidence_ids.join(', ')}</span></div>`}
    ${props.children}
  </li>`;
}

function Checklist(props) {
  return html`<ul class="checklist">${(props.items || []).map((x, i) => html`<${ChecklistItem} key=${x.requirement || i} item=${x}/>`)}</ul>`;
}

function DemoButton(props) {
  const [busy, setBusy] = useState(false);
  const start = async () => {
    setBusy(true);
    try {
      const scenarios = await api('/scenarios');
      const pick = scenarios.find(s => s.equipment_id === 'STORAGE-A')
        || scenarios.find(s => s.key === 'verified-recovery')
        || scenarios.find(s => s.handover_id);
      if (!pick || !pick.handover_id) throw new Error('No seeded scenario available');
      const inv = await api(`/handovers/${pick.handover_id}/investigate`, {});
      props.navigate('/run/' + inv.id);
    } catch (e) {
      if (props.onError) props.onError(e.message);
    } finally {
      setBusy(false);
    }
  };
  return html`<p><${PrimaryButton} disabled=${busy} onClick=${start}>${busy ? 'Starting investigation…' : (props.label || 'Run the demo')}</${PrimaryButton}></p>`;
}

function Layout(props) {
  const [health, setHealth] = useState(null);
  useEffect(() => {
    let live = true;
    fetch('/health')
      .then(r => r.ok ? r.json() : null)
      .then(d => { if (live) setHealth(d); })
      .catch(() => {});
    return () => { live = false; };
  }, []);
  const demoMode = health && health.mode === 'offline';
  return html`<div class="app-shell">
    <header class="app-nav">
      <div class="app-nav-inner">
        <a class="brand" href="#/"><span class="brand-mark">SH</span><span>ShiftHandover Guard</span></a>
        <nav aria-label="Primary">
          ${NAV.map(([label, href, page]) => html`<a key=${href}
            class=${'nav-link ' + (props.active === page ? 'active' : '')}
            href=${href}
            aria-current=${props.active === page ? 'page' : undefined}>
            ${NAV_ICONS[page]}<span>${label}</span>
          </a>`)}
        </nav>
        <div class="nav-context">
          ${props.context && html`<a class="context-chip" href=${props.context.href}>${props.context.label}</a>`}
          ${demoMode && html`<span class="demo-mode" title="Offline rule-based mode with simulated demo data">Demo Mode</span>`}
        </div>
      </div>
    </header>
    <main>
      ${props.banner && html`<${Banner} text=${props.banner} kind=${props.bannerKind || 'info'}/>`}
      ${props.children}
      <footer class="app-footer"><p class="muted">Decision support with fictional demo data. It does not certify safety.</p></footer>
    </main>
  </div>`;
}
