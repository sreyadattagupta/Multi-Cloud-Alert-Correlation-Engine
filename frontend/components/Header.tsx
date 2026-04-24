'use client';

interface HeaderProps {
  connected: boolean;
  lastPoll: string | null;
}

export default function Header({ connected, lastPoll }: HeaderProps) {
  const lastPollStr = lastPoll
    ? new Date(lastPoll).toLocaleTimeString()
    : '—';

  return (
    <header
      style={{
        background: 'var(--surface)',
        borderBottom: '1px solid var(--border)',
        padding: '0 24px',
        height: 60,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        position: 'sticky',
        top: 0,
        zIndex: 50,
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
        <svg width="28" height="28" viewBox="0 0 28 28" fill="none">
          <polygon
            points="14,2 26,8 26,20 14,26 2,20 2,8"
            fill="rgba(0,255,157,0.1)"
            stroke="#00ff9d"
            strokeWidth="1.5"
          />
          <circle cx="14" cy="14" r="4" fill="#00ff9d" />
          <line x1="14" y1="6" x2="14" y2="10" stroke="#00ff9d" strokeWidth="1.5" />
          <line x1="14" y1="18" x2="14" y2="22" stroke="#00ff9d" strokeWidth="1.5" />
          <line x1="6" y1="10" x2="10" y2="12" stroke="#00ff9d" strokeWidth="1.5" />
          <line x1="18" y1="16" x2="22" y2="18" stroke="#00ff9d" strokeWidth="1.5" />
          <line x1="6" y1="18" x2="10" y2="16" stroke="#00ff9d" strokeWidth="1.5" />
          <line x1="18" y1="12" x2="22" y2="10" stroke="#00ff9d" strokeWidth="1.5" />
        </svg>
        <div>
          <div style={{ fontSize: 15, fontWeight: 700, color: '#f1f5f9', letterSpacing: '0.02em' }}>
            Multi-Cloud Alert Correlation Engine
          </div>
          <div style={{ fontSize: 10, color: '#64748b', letterSpacing: '0.08em' }}>
            AWS · AZURE · GCP · UNIFIED PIPELINE
          </div>
        </div>
      </div>

      <div style={{ display: 'flex', alignItems: 'center', gap: 20 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 12, color: '#64748b' }}>
          <span>Last poll:</span>
          <span style={{ color: '#94a3b8' }}>{lastPollStr}</span>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 12 }}>
          <div
            className={connected ? 'animate-pulse-dot' : ''}
            style={{
              width: 8,
              height: 8,
              borderRadius: '50%',
              background: connected ? 'var(--green)' : 'var(--red)',
            }}
          />
          <span style={{ color: connected ? 'var(--green)' : 'var(--red)' }}>
            {connected ? 'LIVE' : 'OFFLINE'}
          </span>
        </div>
        <div style={{ fontSize: 11, color: '#475569' }}>
          Auto-refresh <span style={{ color: 'var(--green)' }}>3s</span>
        </div>
      </div>
    </header>
  );
}
