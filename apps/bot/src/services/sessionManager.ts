import { LanguageMode, SummaryStyle } from '../types';

export interface ActiveSession {
  sessionId: string;
  guildId: string;
  voiceChannelId: string;
  textChannelId: string;
  startedByUserId: string;
  languageMode: LanguageMode;
  summaryStyle: SummaryStyle;
  startedAt: Date;
  participants: Map<string, string>; // userId -> displayName
}

class SessionManager {
  private sessions = new Map<string, ActiveSession>(); // guildId -> session

  start(session: ActiveSession): void {
    this.sessions.set(session.guildId, session);
  }

  get(guildId: string): ActiveSession | undefined {
    return this.sessions.get(guildId);
  }

  end(guildId: string): ActiveSession | undefined {
    const session = this.sessions.get(guildId);
    this.sessions.delete(guildId);
    return session;
  }

  has(guildId: string): boolean {
    return this.sessions.has(guildId);
  }

  addParticipant(guildId: string, userId: string, displayName: string): void {
    const session = this.sessions.get(guildId);
    if (session) {
      session.participants.set(userId, displayName);
    }
  }

  removeParticipant(guildId: string, userId: string): void {
    const session = this.sessions.get(guildId);
    if (session) {
      session.participants.delete(userId);
    }
  }
}

export const sessionManager = new SessionManager();
