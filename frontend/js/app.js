const ROUTES = [
  [/^#\/$/, 'overview', false],
  [/^#\/intake$/, 'intake', false],
  [/^#\/run\/(\d+)$/, 'run', true],
  [/^#\/facts\/(\d+)$/, 'facts', true],
  [/^#\/verification\/(\d+)$/, 'verification', true],
  [/^#\/review\/(\d+)$/, 'review', true],
  [/^#\/closure$/, 'closure', false],
  [/^#\/closure\/(\d+)$/, 'closure', true],
  [/^#\/demos$/, 'demos', false],
];

function useRoute() {
  const [route, setRoute] = useState(location.hash || '#/');
  useEffect(() => {
    const on = () => setRoute(location.hash || '#/');
    addEventListener('hashchange', on);
    return () => removeEventListener('hashchange', on);
  }, []);
  return route;
}

function App() {
  const route = useRoute();
  let page = null, params = {};
  for (const [pattern, name, hasId] of ROUTES) {
    const m = route.match(pattern);
    if (m) {
      page = name;
      if (hasId) params = {id: Number(m[1])};
      break;
    }
  }
  const Page = page && Pages[page];
  const navigate = path => { location.hash = '#' + path; };
  const investigationPage = ['run', 'facts', 'verification', 'review'].includes(page);
  const context = investigationPage && params.id
    ? {label: 'Investigation #' + params.id, href: '#/run/' + params.id}
    : page === 'closure' && params.id
      ? {label: 'Incident #' + params.id, href: '#/closure/' + params.id}
      : page === 'closure'
        ? {label: 'Closure', href: '#/closure'}
        : null;
  return html`<${Layout} active=${page} context=${context}>
    ${Page ? html`<${Page} params=${params} navigate=${navigate}/>`
      : html`<section><p>Unknown route. Go to the <a href="#/">Overview</a>.</p></section>`}
  <//>`;
}

ReactDOM.createRoot(document.getElementById('root')).render(html`<${App}/>`);
