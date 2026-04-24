'use client';

import { useState, useMemo } from 'react';
import type { Alert, Provider, Severity } from '@/lib/types';

interface AlertTableProps {
  alerts: Alert[];
}

const BADGE_STYLE: Record<string, { background: string; color: string; border: string }> = {
  critical:      { background: 'rgba(255,77,109,0.15)',  color: '#ff4d6d', border: '1px solid rgba(255,77,109,0.4)' },
  high:          { background: 'rgba(255,159,28,0.15)', color: '#ff9f1c', border: '1px solid rgba(255,159,28,0.4)' },
  medium:        { background: 'rgba(248,228,92,0.15)', color: '#f8e45c', border: '1px solid rgba(248,228,92,0.4)' },
  low:           { background: 'rgba(91,192,235,0.15)', color: '#5bc0eb', border: '1px solid rgba(91,192,235,0.4)' },
  informational: { background: 'rgba(199,125,255,0.15)',color: '#c77dff', border: '1px solid rgba(199,125,255,0.4)' },
  aws:     { background: 'rgba(255,159,28,0.12)', color: '#ff9f1c', border: '1px solid rgba(255,159,28,0.3)' },
  azure:   { background: 'rgba(0,120,212,0.15)',  color: '#5bc0eb', border: '1px solid rgba(91,192,235,0.3)' },
  gcp:     { background: 'rgba(52,211,153,0.12)', color: '#34d399', border: '1px solid rgba(52,211,153,0.3)' },
  webhook: { background: 'rgba(199,125,255,0.12)',color: '#c77dff', border: '1px solid rgba(199,125,255,0.3)' },
};

function Badge({ label, type }: { label: string; type: string }) {
  const s = BADGE_STYLE[type] ?? { background: 'rgba(100,116,139,0.15)', color: '#94a3b8', border: '1px solid rgba(100,116,139,0.3)' };
  return (
    <span style={{
      display: 'inline-flex', alignItems: 'center',
      padding: '2px 10px', borderRadius: 999,
      fontSize: 11, fontWeight: 700, letterSpacing: '0.05em',
      ...s,
    }}>
      {label}
    </span>
  );
}

function formatTime(iso: string): string {
  const d = new Date(iso);
  const diff = Math.floor((Date.now() - d.getTime()) / 1000);
  if (diff < 5) return 'just now';
  if (diff < 60) return `${diff}s ago`;
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
  return d.toLocaleTimeString();
}

export default function AlertTable({ alerts }: AlertTableProps) {
  const [search, setSearch] = useState('');
  const [provFilter, setProvFilter] = useState('');
  const [sevFilter, setSevFilter] = useState('');

  const filtered = useMemo(() => {
    let result = alerts;
    if (search) {
      const q = search.toLowerCase();
      result = result.filter(a =>
        a.title.toLowerCase().includes(q) ||
        (a.resource_id ?? '').toLowerCase().includes(q) ||
        (a.description ?? '').toLowerCase().includes(q)
      );
    }
    if (provFilter) result = result.filter(a => a.provider === provFilter);
    if (sevFilter) result = result.filter(a => a.severity === sevFilter);
    return result;
  }, [alerts, search, provFilter, sevFilter]);

  const inputStyle = { width: 'auto' as const };

  return (
    <div style={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 12, overflow: 'hidden' }}>
      <div style={{
        padding: '16px 20px',
        borderBottom: '1px solid var(--border)',
        display: 'flex', alignItems: 'center', justifyContent: 'space-between',
        gap: 12, flexWrap: 'wrap' as const,
      }}>
        <div style={{ fontSize: 12, fontWeight: 700, color: '#94a3b8', letterSpacing: '0.08em' }}>ALERT FEED</div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' as const }}>
          <input
            type="text"
            placeholder="Search title / resource…"
            value={search}
            onChange={e => setSearch(e.target.value)}
            style={{ ...inputStyle, width: 220 }}
          />
          <select value={provFilter} onChange={e => setProvFilter(e.target.value)} style={{ ...inputStyle, width: 130 }}>
            <option value="">All providers</option>
            <option value="aws">AWS</option>
            <option value="azure">Azure</option>
            <option value="gcp">GCP</option>
            <option value="webhook">Webhook</option>
          </select>
          <select value={sevFilter} onChange={e => setSevFilter(e.target.value)} style={{ ...inputStyle, width: 130 }}>
            <option value="">All severities</option>
            <option value="critical">Critical</option>
            <option value="high">High</option>
            <option value="medium">Medium</option>
            <option value="low">Low</option>
            <option value="informational">Informational</option>
          </select>
          <button
            onClick={() => { setSearch(''); setProvFilter(''); setSevFilter(''); }}
            style={{
              background: 'transparent', color: '#94a3b8', border: '1px solid var(--border)',
              borderRadius: 8, padding: '8px 16px', cursor: 'pointer', fontFamily: 'inherit',
              fontSize: 12, transition: 'border-color 0.2s, color 0.2s',
            }}
          >
            Clear
          </button>
          <span style={{ fontSize: 12, color: '#475569', whiteSpace: 'nowrap' as const }}>
            {filtered.length} alert{filtered.length !== 1 ? 's' : ''}
          </span>
        </div>
      </div>

      <div style={{ overflowX: 'auto' }}>
        <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 12 }}>
          <thead>
            <tr style={{ background: 'var(--surface2)', borderBottom: '1px solid var(--border)' }}>
              {['SEVERITY', 'PROVIDER', 'TITLE', 'RESOURCE', 'REGION', 'FINGERPRINT', 'TIME'].map(h => (
                <th key={h} style={{ padding: '10px 16px', textAlign: 'left', color: '#64748b', fontWeight: 600, letterSpacing: '0.06em', whiteSpace: 'nowrap' }}>
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {filtered.length === 0 ? (
              <tr>
                <td colSpan={7} style={{ padding: 48, textAlign: 'center', color: '#475569' }}>
                  <div style={{ fontSize: 32, marginBottom: 12 }}>◈</div>
                  <div style={{ fontSize: 14 }}>No alerts match your filters</div>
                </td>
              </tr>
            ) : (
              filtered.map((a, i) => (
                <tr
                  key={a.alert_id}
                  style={{
                    borderBottom: '1px solid var(--border)',
                    background: i % 2 === 0 ? 'transparent' : 'rgba(26,34,54,0.4)',
                    transition: 'background 0.2s',
                  }}
                  onMouseEnter={e => { (e.currentTarget as HTMLElement).style.background = 'var(--surface2)'; }}
                  onMouseLeave={e => { (e.currentTarget as HTMLElement).style.background = i % 2 === 0 ? 'transparent' : 'rgba(26,34,54,0.4)'; }}
                >
                  <td style={{ padding: '10px 16px', whiteSpace: 'nowrap' }}>
                    <Badge label={a.severity.toUpperCase()} type={a.severity} />
                  </td>
                  <td style={{ padding: '10px 16px', whiteSpace: 'nowrap' }}>
                    <Badge label={a.provider.toUpperCase()} type={a.provider} />
                  </td>
                  <td style={{ padding: '10px 16px', maxWidth: 280 }}>
                    <div style={{ color: '#f1f5f9', fontWeight: 500, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }} title={a.title}>
                      {a.title}
                    </div>
                    {a.description && (
                      <div style={{ color: '#475569', fontSize: 11, marginTop: 2, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }} title={a.description}>
                        {a.description}
                      </div>
                    )}
                  </td>
                  <td style={{ padding: '10px 16px', color: '#94a3b8', maxWidth: 180, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }} title={a.resource_id}>
                    {a.resource_id || '—'}
                  </td>
                  <td style={{ padding: '10px 16px', color: '#64748b', whiteSpace: 'nowrap' }}>
                    {a.region || '—'}
                  </td>
                  <td style={{ padding: '10px 16px', whiteSpace: 'nowrap' }}>
                    <code style={{ fontSize: 11, color: '#475569', background: 'var(--surface2)', padding: '2px 6px', borderRadius: 4 }}>
                      {a.fingerprint}
                    </code>
                  </td>
                  <td style={{ padding: '10px 16px', color: '#475569', whiteSpace: 'nowrap', fontSize: 11 }}>
                    {formatTime(a.timestamp)}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
