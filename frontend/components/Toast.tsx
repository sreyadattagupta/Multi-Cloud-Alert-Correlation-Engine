'use client';

import { useEffect } from 'react';

interface ToastProps {
  message: string;
  type: 'success' | 'error';
  onDismiss: () => void;
}

export default function Toast({ message, type, onDismiss }: ToastProps) {
  useEffect(() => {
    const t = setTimeout(onDismiss, 3500);
    return () => clearTimeout(t);
  }, [onDismiss]);

  const styles = type === 'success'
    ? { background: 'rgba(0,255,157,0.15)', border: '1px solid rgba(0,255,157,0.4)', color: 'var(--green)' }
    : { background: 'rgba(255,77,109,0.15)', border: '1px solid rgba(255,77,109,0.4)', color: 'var(--red)' };

  return (
    <div
      className="animate-toast"
      style={{
        position: 'fixed', bottom: 24, right: 24,
        padding: '12px 20px', borderRadius: 8,
        fontSize: 13, fontWeight: 600, zIndex: 100,
        ...styles,
      }}
    >
      {message}
    </div>
  );
}
