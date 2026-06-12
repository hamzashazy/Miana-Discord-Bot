import fs from 'fs';
import path from 'path';
import { pipeline } from 'stream/promises';
import { AudioFile } from '../types';

interface UserAudioState {
  userId: string;
  displayName: string;
  filePath: string;
  writeStream: fs.WriteStream;
  headerWritten: boolean;
  sampleCount: number;
}

export class AudioManager {
  private sessionDir: string;
  private userAudio = new Map<string, UserAudioState>();
  private readonly SAMPLE_RATE = 16000;
  private readonly CHANNELS = 1;
  private readonly BIT_DEPTH = 16;

  constructor(sessionId: string, baseStoragePath: string) {
    this.sessionDir = path.join(baseStoragePath, sessionId);
    fs.mkdirSync(this.sessionDir, { recursive: true });
  }

  getSessionDir(): string {
    return this.sessionDir;
  }

  initUserTrack(userId: string, displayName: string): string {
    const sanitized = displayName.replace(/[^a-z0-9_-]/gi, '_').toLowerCase();
    const filePath = path.join(this.sessionDir, `${userId}_${sanitized}.wav`);

    const writeStream = fs.createWriteStream(filePath);
    // Write placeholder WAV header; will be fixed on finalize
    writeStream.write(this.buildWavHeader(0));

    this.userAudio.set(userId, {
      userId,
      displayName,
      filePath,
      writeStream,
      headerWritten: true,
      sampleCount: 0,
    });

    return filePath;
  }

  writePcmChunk(userId: string, pcmData: Buffer): void {
    const state = this.userAudio.get(userId);
    if (!state) return;
    if (state.sampleCount === 0) {
      console.log(`[Audio] First PCM chunk for ${state.displayName} (${pcmData.length} bytes)`);
    }
    state.writeStream.write(pcmData);
    // 16-bit = 2 bytes per sample, mono
    state.sampleCount += pcmData.length / 2;
  }

  async finalizeUserTrack(userId: string): Promise<string | null> {
    const state = this.userAudio.get(userId);
    if (!state) return null;

    await new Promise<void>((resolve, reject) => {
      state.writeStream.end(resolve);
      state.writeStream.on('error', reject);
    });

    // Rewrite the WAV header with correct sample count
    const fd = fs.openSync(state.filePath, 'r+');
    const header = this.buildWavHeader(state.sampleCount);
    fs.writeSync(fd, header, 0, header.length, 0);
    fs.closeSync(fd);

    this.userAudio.delete(userId);
    return state.filePath;
  }

  async finalizeAll(): Promise<AudioFile[]> {
    const audioFiles: AudioFile[] = [];
    const userIds = Array.from(this.userAudio.keys());

    for (const userId of userIds) {
      const state = this.userAudio.get(userId)!;
      const filePath = await this.finalizeUserTrack(userId);
      const seconds = (state.sampleCount / this.SAMPLE_RATE).toFixed(1);
      console.log(`[Audio] Finalized ${state.displayName}: ${state.sampleCount} samples (~${seconds}s)`);
      if (filePath && state.sampleCount > 0) {
        audioFiles.push({
          user_id: userId,
          display_name: state.displayName,
          file_path: filePath,
        });
      }
    }

    return audioFiles;
  }

  hasUserTrack(userId: string): boolean {
    return this.userAudio.has(userId);
  }

  private buildWavHeader(sampleCount: number): Buffer {
    const bitsPerSample = this.BIT_DEPTH;
    const numChannels = this.CHANNELS;
    const sampleRate = this.SAMPLE_RATE;
    const byteRate = (sampleRate * numChannels * bitsPerSample) / 8;
    const blockAlign = (numChannels * bitsPerSample) / 8;
    const dataSize = sampleCount * blockAlign;
    const fileSize = 36 + dataSize;

    const buf = Buffer.alloc(44);
    buf.write('RIFF', 0);
    buf.writeUInt32LE(fileSize, 4);
    buf.write('WAVE', 8);
    buf.write('fmt ', 12);
    buf.writeUInt32LE(16, 16);         // PCM chunk size
    buf.writeUInt16LE(1, 20);          // PCM format
    buf.writeUInt16LE(numChannels, 22);
    buf.writeUInt32LE(sampleRate, 24);
    buf.writeUInt32LE(byteRate, 28);
    buf.writeUInt16LE(blockAlign, 32);
    buf.writeUInt16LE(bitsPerSample, 34);
    buf.write('data', 36);
    buf.writeUInt32LE(dataSize, 40);

    return buf;
  }
}
