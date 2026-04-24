'use client';

import { useEffect, useRef } from 'react';
import {
  Chart,
  ArcElement,
  BarElement,
  CategoryScale,
  LinearScale,
  Tooltip,
  Legend,
  type ChartData,
} from 'chart.js';
import { Doughnut, Bar } from 'react-chartjs-2';
import type { Stats } from '@/lib/types';

Chart.register(ArcElement, BarElement, CategoryScale, LinearScale, Tooltip, Legend);

const PROVIDER_COLORS: Record<string, string> = {
  aws: '#ff9f1c',
  azure: '#5bc0eb',
  gcp: '#34d399',
  webhook: '#c77dff',
};
const SEVERITY_COLORS: Record<string, string> = {
  critical: '#ff4d6d',
  high: '#ff9f1c',
  medium: '#f8e45c',
  low: '#5bc0eb',
  informational: '#c77dff',
};
const SEV_ORDER = ['critical', 'high', 'medium', 'low', 'informational'];

const tooltipDefaults = {
  backgroundColor: '#1a2236',
  borderColor: '#1e2d45',
  borderWidth: 1,
  titleColor: '#f1f5f9',
  bodyColor: '#94a3b8',
};

interface ChartsProps {
  stats: Stats | null;
}

export default function Charts({ stats }: ChartsProps) {
  const providerData: ChartData<'doughnut'> = {
    labels: Object.keys(stats?.by_provider ?? {}).map(p => p.toUpperCase()),
    datasets: [{
      data: Object.values(stats?.by_provider ?? {}),
      backgroundColor: Object.keys(stats?.by_provider ?? {}).map(p => PROVIDER_COLORS[p] || '#64748b'),
      borderWidth: 0,
      hoverOffset: 6,
    }],
  };

  const sevKeys = SEV_ORDER.filter(s => stats?.by_severity?.[s]);
  const severityData: ChartData<'bar'> = {
    labels: sevKeys.map(s => s.toUpperCase()),
    datasets: [{
      data: sevKeys.map(s => stats?.by_severity?.[s] ?? 0),
      backgroundColor: sevKeys.map(s => SEVERITY_COLORS[s]),
      borderRadius: 4,
      borderSkipped: false as const,
    }],
  };

  const cardStyle = {
    background: 'var(--surface)',
    border: '1px solid var(--border)',
    borderRadius: 12,
    padding: 20,
  };

  return (
    <>
      <div style={cardStyle}>
        <div style={{ fontSize: 12, fontWeight: 700, color: '#94a3b8', letterSpacing: '0.08em', marginBottom: 16 }}>
          ALERTS BY PROVIDER
        </div>
        <div style={{ position: 'relative', height: 200 }}>
          <Doughnut
            data={providerData}
            options={{
              cutout: '65%',
              maintainAspectRatio: false,
              plugins: {
                legend: { position: 'right', labels: { boxWidth: 12, padding: 12, color: '#94a3b8' } },
                tooltip: tooltipDefaults,
              },
            }}
          />
        </div>
      </div>

      <div style={cardStyle}>
        <div style={{ fontSize: 12, fontWeight: 700, color: '#94a3b8', letterSpacing: '0.08em', marginBottom: 16 }}>
          ALERTS BY SEVERITY
        </div>
        <div style={{ position: 'relative', height: 200 }}>
          <Bar
            data={severityData}
            options={{
              maintainAspectRatio: false,
              indexAxis: 'y' as const,
              plugins: {
                legend: { display: false },
                tooltip: tooltipDefaults,
              },
              scales: {
                x: { grid: { color: '#1e2d45' }, ticks: { color: '#64748b' } },
                y: { grid: { display: false }, ticks: { color: '#94a3b8' } },
              },
            }}
          />
        </div>
      </div>
    </>
  );
}
