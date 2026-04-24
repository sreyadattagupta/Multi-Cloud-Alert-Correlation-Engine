'use client';

import { useState } from 'react';
import { sendWebhookAlert } from '@/lib/api';

interface WebhookFormProps {
  onSent: () => void;
  onToast: (msg: string, type: 'success' | 'error') => void;
}

export default function WebhookForm({ onSent, onToast }: WebhookFormProps) {
  const [title, setTitle] = useState('');
  const [severity, setSeverity] = useState('high');
  const [provider, setProvider] = useState('webhook');
  const [resource, setResource] = useState('');
  const [region, setRegion] = useState('');
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    try {
      const data = await sendWebhookAlert({
        title,
        severity,
        provider,
        resource_id: resource || 'ui-test',
        region: region || 'unknown',
      });
      onToast(`Alert accepted — ID: ${data.alert_ids[0].slice(0, 8)}…`, 'success');
      setTitle('');
      onSent();
    } catch {
      onToast('Failed to send alert', 'error');
    } finally {
      setLoading(false);
    }
  }

  const selectStyle = { width: '100%' };

  return (
    <div
      style={{
        background: 'var(--surface)',
        border: '1px solid var(--border)',
        borderRadius: 12,
        padding: 20,
      }}
    >
      <div style={{ fontSize: 12, fontWeight: 700, color: '#94a3b8', letterSpacing: '0.08em', marginBottom: 16 }}>
        SEND TEST ALERT
      </div>
      <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
        <input
          type="text"
          placeholder="Alert title *"
          required
          value={title}
          onChange={e => setTitle(e.target.value)}
        />
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 }}>
          <select value={severity} onChange={e => setSeverity(e.target.value)} style={selectStyle}>
            <option value="critical">Critical</option>
            <option value="high">High</option>
            <option value="medium">Medium</option>
            <option value="low">Low</option>
          </select>
          <select value={provider} onChange={e => setProvider(e.target.value)} style={selectStyle}>
            <option value="webhook">Webhook</option>
            <option value="aws">AWS</option>
            <option value="azure">Azure</option>
            <option value="gcp">GCP</option>
          </select>
        </div>
        <input
          type="text"
          placeholder="Resource ID (optional)"
          value={resource}
          onChange={e => setResource(e.target.value)}
        />
        <input
          type="text"
          placeholder="Region (optional)"
          value={region}
          onChange={e => setRegion(e.target.value)}
        />
        <button
          type="submit"
          disabled={loading}
          style={{
            background: 'linear-gradient(135deg, #00cc7d, #00ff9d)',
            color: '#0a0e1a',
            fontWeight: 700,
            border: 'none',
            borderRadius: 8,
            padding: '10px 20px',
            cursor: loading ? 'not-allowed' : 'pointer',
            fontFamily: 'inherit',
            fontSize: 13,
            letterSpacing: '0.03em',
            opacity: loading ? 0.7 : 1,
            transition: 'opacity 0.2s, transform 0.1s',
          }}
        >
          {loading ? 'SENDING…' : 'SEND ALERT →'}
        </button>
      </form>
    </div>
  );
}
