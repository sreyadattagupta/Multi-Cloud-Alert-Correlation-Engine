'use client';

import type { Stats } from '@/lib/types';

interface StatCardsProps {
  stats: Stats | null;
}

function Card({ label, value, sub, valueColor }: {
  label: string;
  value: string;
  sub: string;
  valueColor?: string;
}) {
  return (
    <div
      style={{
        background: 'var(--surface)',
        border: '1px solid var(--border)',
        borderRadius: 12,
        padding: 20,
        transition: 'border-color 0.3s, box-shadow 0.3s',
      }}
      onMouseEnter={e => {
        (e.currentTarget as HTMLElement).style.borderColor = 'var(--green)';
        (e.currentTarget as HTMLElement).style.boxShadow = '0 0 20px rgba(0,255,157,0.08)';
      }}
      onMouseLeave={e => {
        (e.currentTarget as HTMLElement).style.borderColor = 'var(--border)';
        (e.currentTarget as HTMLElement).style.boxShadow = 'none';
      }}
    >
      <div style={{ fontSize: 11, color: '#64748b', letterSpacing: '0.1em', marginBottom: 8 }}>
        {label}
      </div>
      <div style={{ fontSize: 36, fontWeight: 700, color: valueColor || '#f1f5f9', lineHeight: 1 }}>
        {value}
      </div>
      <div style={{ fontSize: 11, color: '#475569', marginTop: 6 }}>{sub}</div>
    </div>
  );
}

export default function StatCards({ stats }: StatCardsProps) {
  const dedupColor =
    !stats ? 'var(--green)'
    : stats.dedup_rate_pct > 50 ? 'var(--orange)'
    : stats.dedup_rate_pct > 20 ? '#f8e45c'
    : 'var(--green)';

  const errorColor = stats && stats.errors > 0 ? 'var(--red)' : 'var(--green)';

  return (
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4,1fr)', gap: 16, marginBottom: 24 }}>
      <Card
        label="TOTAL INGESTED"
        value={stats ? stats.total_ingested.toLocaleString() : '—'}
        sub="all-time alerts received"
        valueColor="var(--green)"
      />
      <Card
        label="ACTIVE UNIQUE"
        value={stats ? stats.active_unique.toLocaleString() : '—'}
        sub="in dedup window"
      />
      <Card
        label="DEDUP RATE"
        value={stats ? `${stats.dedup_rate_pct}%` : '—'}
        sub="duplicates suppressed"
        valueColor={dedupColor}
      />
      <Card
        label="PIPELINE ERRORS"
        value={stats ? stats.errors.toLocaleString() : '—'}
        sub="collection failures"
        valueColor={errorColor}
      />
    </div>
  );
}
