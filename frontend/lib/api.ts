import type { Alert, Stats } from './types';

export async function fetchStats(): Promise<Stats> {
  const res = await fetch('/api/stats', { cache: 'no-store' });
  if (!res.ok) throw new Error('stats fetch failed');
  return res.json();
}

export async function fetchAlerts(params?: {
  provider?: string;
  severity?: string;
  limit?: number;
}): Promise<Alert[]> {
  const url = new URL('/api/alerts', window.location.origin);
  url.searchParams.set('limit', String(params?.limit ?? 200));
  if (params?.provider) url.searchParams.set('provider', params.provider);
  if (params?.severity) url.searchParams.set('severity', params.severity);

  const res = await fetch(url.toString(), { cache: 'no-store' });
  if (!res.ok) throw new Error('alerts fetch failed');
  return res.json();
}

export async function sendWebhookAlert(payload: {
  title: string;
  severity: string;
  provider: string;
  resource_id: string;
  region: string;
}): Promise<{ alert_ids: string[] }> {
  const res = await fetch('/webhook/alert', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error('webhook send failed');
  return res.json();
}
