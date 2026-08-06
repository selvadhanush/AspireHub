import { useEffect, useRef } from 'react';
import mermaid from 'mermaid';
import { sanitizeChart } from '../utils/mermaidSanitize';

// Duotone theme mirroring styles/tokens.css (--panel/--panel-raised/
// --verdigris/--copper/--text) so generated diagrams belong to the same
// system as the rest of the UI. Mermaid renders to inline SVG at init time,
// so these have to be literal values rather than CSS var() references.
mermaid.initialize({
  startOnLoad: true,
  theme: 'base',
  securityLevel: 'loose',
  fontFamily: 'IBM Plex Mono, monospace',
  themeVariables: {
    background: '#131f1a',
    primaryColor: '#1a2b24',
    primaryTextColor: '#eef2ee',
    primaryBorderColor: '#5fbfa8',
    lineColor: '#5fbfa8',
    secondaryColor: '#e08148',
    secondaryTextColor: '#eef2ee',
    tertiaryColor: '#16211d',
    textColor: '#eef2ee',
  },
  flowchart: {
    useMaxWidth: true,
    htmlLabels: true,
    curve: 'basis',
  },
});

export default function Mermaid({ chart }) {
  const ref = useRef(null);

  useEffect(() => {
    if (ref.current && chart) {
      try {
        const sanitized = sanitizeChart(chart);
        ref.current.innerHTML = sanitized;
        ref.current.removeAttribute('data-processed');
        mermaid.contentLoaded();
      } catch (err) {
        console.error('Mermaid render error:', err);
      }
    }
  }, [chart]);

  return (
    <div className="mermaid-wrapper">
      <div key={chart} className="mermaid" ref={ref}>
        {chart}
      </div>
    </div>
  );
}
