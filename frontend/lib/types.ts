export type Severity = 'critical' | 'high' | 'medium' | 'low' | 'informational';
export type Provider = 'aws' | 'azure' | 'gcp' | 'webhook';

export interface Alert {
  alert_id: string;
  fingerprint: string;
  provider: Provider;
  severity: Severity;
  title: string;
  description: string;
  resource_id: string;
  region: string;
  timestamp: string;
  tags: Record<string, string>;
  deduplicated: boolean;
  dedup_count: number;
}

export interface Stats {
  total_ingested: number;
  total_deduplicated: number;
  active_unique: number;
  dedup_rate: number;
  dedup_rate_pct: number;
  errors: number;
  last_poll: string | null;
  poll_duration_ms: number;
  by_provider: Record<string, number>;
  by_severity: Record<string, number>;
}
