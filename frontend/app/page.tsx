'use client';

import { useCallback, useEffect, useState } from 'react';
import { fetchAlerts, fetchStats } from '@/lib/api';
import type { Alert, Stats } from '@/lib/types';
import Header from '@/components/Header';
import StatCards from '@/components/StatCards';
import Charts from '@/components/Charts';
import WebhookForm from '@/components/WebhookForm';
import AlertTable from '@/components/AlertTable';
import Toast from '@/components/Toast';

interface ToastState {
  message: string;
  type: 'success' | 'error';
  id: number;
}

export default function Dashboard() {
  const [stats, setStats] = useState<Stats | null>(null);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [connected, setConnected] = useState(false);
  const [toast, setToast] = useState<ToastState | null>(null);

  const showToast = useCallback((message: string, type: 'success' | 'error') => {
    setToast({ message, type, id: Date.now() });
  }, []);

  const refresh = useCallback(async () => {
    try {
      const [s, a] = await Promise.all([fetchStats(), fetchAlerts()]);
      setStats(s);
      setAlerts(a);
      setConnected(true);
      if (typeof document !== 'undefined') {
        document.title = `[${s.active_unique}] Alert Engine`;
      }
    } catch {
      setConnected(false);
    }
  }, []);

  useEffect(() => {
    refresh();
    const id = setInterval(refresh, 3000);
    return () => clearInterval(id);
  }, [refresh]);

  return (
    <>
      <Header connected={connected} lastPoll={stats?.last_poll ?? null} />

      <main style={{ padding: 24, maxWidth: 1600, margin: '0 auto' }}>
        <StatCards stats={stats} />

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: 16, marginBottom: 24 }}>
          <Charts stats={stats} />
          <WebhookForm onSent={refresh} onToast={showToast} />
        </div>

        <AlertTable alerts={alerts} />
      </main>

      {toast && (
        <Toast
          key={toast.id}
          message={toast.message}
          type={toast.type}
          onDismiss={() => setToast(null)}
        />
      )}
    </>
  );
}
