const enabled = import.meta.env.VITE_ENABLE_LOGS !== 'false';
const prefix = '[CBIR UI]';

function emit(level, event, details = {}) {
  if (!enabled) return;
  const payload = { timestamp: new Date().toISOString(), event, ...details };
  console[level](`${prefix} ${event}`, payload);
}

export const clientLogger = {
  info: (event, details) => emit('info', event, details),
  warn: (event, details) => emit('warn', event, details),
  error: (event, details) => emit('error', event, details),
};
