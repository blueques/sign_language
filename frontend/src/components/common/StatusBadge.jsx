export default function StatusBadge({ status, text }) {
  const styles = {
    success: 'badge-green',
    error: 'badge-red',
    warning: 'badge-yellow',
    info: 'badge-blue',
    recording: 'badge bg-red-100 text-red-800 animate-pulse',
    processing: 'badge bg-purple-100 text-purple-800 animate-pulse',
    connected: 'badge-green',
    disconnected: 'badge-red',
  };

  return <span className={styles[status] || 'badge-blue'}>{text || status}</span>;
}
