export type RecordingStatus = 'recording' | 'processing' | 'completed' | 'failed';
export type LanguageMode = 'auto' | 'english' | 'urdu' | 'mixed';
export type SummaryStyle = 'short' | 'detailed' | 'executive';

export interface RecordingSession {
  id: string;
  guild_id: string;
  voice_channel_id: string;
  text_channel_id: string;
  started_by_user_id: string;
  status: RecordingStatus;
  language_mode: LanguageMode;
  summary_style: SummaryStyle;
  started_at: string;
  ended_at?: string;
  audio_path?: string;
  transcript_path?: string;
  summary_path?: string;
  created_at: string;
}

export interface RecordingParticipant {
  id: string;
  session_id: string;
  discord_user_id: string;
  display_name: string;
  joined_at: string;
  left_at?: string;
}

export interface TranscriptSegment {
  id: string;
  session_id: string;
  speaker_user_id?: string;
  speaker_name: string;
  start_seconds: number;
  end_seconds: number;
  language?: string;
  raw_text: string;
  clean_text?: string;
  confidence?: number;
}

export interface ActionItem {
  id: string;
  session_id: string;
  task: string;
  owner?: string;
  deadline?: string;
  context?: string;
  status: 'open' | 'done';
}

export interface TranscriptionJob {
  session_id: string;
  audio_files: AudioFile[];
  language_mode: LanguageMode;
  summary_style: SummaryStyle;
  guild_id: string;
  voice_channel_id: string;
  text_channel_id: string;
  started_by_user_id: string;
  started_at: string; // ISO string
}

export interface AudioFile {
  user_id: string;
  display_name: string;
  file_path: string;
}

export interface MeetingNotes {
  session_id: string;
  summary: string;
  key_decisions: string[];
  action_items: ActionItemNote[];
  discussion_points: string[];
  risks_blockers: string[];
  full_transcript: TranscriptLine[];
}

export interface ActionItemNote {
  task: string;
  owner?: string;
  deadline?: string;
  context?: string;
}

export interface TranscriptLine {
  speaker: string;
  timestamp: string;
  text: string;
  language?: string;
}
