import 'dotenv/config';

function required(key: string): string {
  const val = process.env[key];
  if (!val) throw new Error(`Missing required environment variable: ${key}`);
  return val;
}

function optional(key: string, fallback: string): string {
  return process.env[key] ?? fallback;
}

export const config = {
  discord: {
    token: required('DISCORD_TOKEN'),
    clientId: required('DISCORD_CLIENT_ID'),
    guildId: process.env['DISCORD_GUILD_ID'],
  },
  redis: {
    url: optional('REDIS_URL', 'redis://localhost:6379'),
  },
  api: {
    baseUrl: optional('API_BASE_URL', 'http://localhost:8000'),
    internalSecret: optional('INTERNAL_API_SECRET', 'changeme'),
  },
  audio: {
    storagePath: optional('AUDIO_STORAGE_PATH', '/tmp/audio'),
    retentionHours: parseInt(optional('AUDIO_RETENTION_HOURS', '24')),
  },
  defaults: {
    language: optional('DEFAULT_LANGUAGE', 'auto'),
    summaryStyle: optional('DEFAULT_SUMMARY_STYLE', 'detailed'),
  },
};
