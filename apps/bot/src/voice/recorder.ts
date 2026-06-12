import {
  VoiceConnection,
  VoiceReceiver,
  EndBehaviorType,
  joinVoiceChannel,
  VoiceConnectionStatus,
} from '@discordjs/voice';
import { Guild, VoiceChannel } from 'discord.js';
import prism from 'prism-media';
import { Transform, TransformCallback } from 'stream';
import { AudioManager } from './audioManager';
import { sessionManager } from '../services/sessionManager';
import { config } from '../config';
import type { AudioFile } from '../types';

// Transform: resample 48kHz stereo 16-bit PCM → 16kHz mono 16-bit PCM
class ResampleToMono extends Transform {
  _transform(chunk: Buffer, _encoding: BufferEncoding, callback: TransformCallback): void {
    // prism opus decoder outputs 48kHz stereo 16-bit PCM
    // 48000 / 16000 = 3x downsample, stereo → mono
    const inputSamples = chunk.length / 4; // 2ch * 2 bytes
    const outputSamples = Math.floor(inputSamples / 3);
    const out = Buffer.alloc(outputSamples * 2);

    for (let i = 0; i < outputSamples; i++) {
      const srcIdx = Math.floor(i * 3) * 4;
      if (srcIdx + 3 >= chunk.length) break;
      const left = chunk.readInt16LE(srcIdx);
      const right = chunk.readInt16LE(srcIdx + 2);
      const mono = Math.round((left + right) / 2);
      out.writeInt16LE(Math.max(-32768, Math.min(32767, mono)), i * 2);
    }

    this.push(out);
    callback();
  }
}

export class VoiceRecorder {
  private connection: VoiceConnection | null = null;
  private audioManager: AudioManager | null = null;
  private activeDecoders = new Map<string, prism.opus.Decoder>();

  async start(guild: Guild, voiceChannel: VoiceChannel, sessionId: string): Promise<AudioManager> {
    this.audioManager = new AudioManager(sessionId, config.audio.storagePath);

    this.connection = joinVoiceChannel({
      channelId: voiceChannel.id,
      guildId: guild.id,
      // eslint-disable-next-line @typescript-eslint/no-explicit-any
      adapterCreator: guild.voiceAdapterCreator as any,
      selfDeaf: false,
      selfMute: false,
      debug: true,
    });

    this.connection.on('stateChange', (oldState, newState) => {
      console.log(`[Voice] ${oldState.status} → ${newState.status}`);
    });
    this.connection.on('error', (err) => {
      console.error('[Voice] Connection error:', err.message);
    });
    this.connection.on('debug', (msg) => {
      // Keep output readable: drop heartbeat + DAVE decrypt spam
      if (msg.includes('heartbeat')) return;
      if (msg.includes('Failed to decrypt')) return;
      console.log('[Voice:dbg]', msg);
    });

    // Wait for Ready with a long window (90s).
    // Discord frequently migrates voice servers mid-handshake, causing the
    // connection to cycle through signalling→connecting repeatedly before settling.
    // We ignore intermediate cycles and only reject on Destroyed or hard timeout.
    await this.waitForReady(120_000);

    const receiver = this.connection.receiver;

    // Subscribe to users already in channel
    for (const [userId, member] of voiceChannel.members) {
      if (userId !== guild.client.user?.id) {
        sessionManager.addParticipant(guild.id, userId, member.displayName);
        this.subscribeUser(receiver, userId, member.displayName);
      }
    }

    // Subscribe new speakers when they start talking
    receiver.speaking.on('start', (userId) => {
      const session = sessionManager.get(guild.id);
      if (!session) return;
      const member = guild.members.cache.get(userId);
      const displayName = member?.displayName ?? userId;
      if (!session.participants.has(userId)) {
        sessionManager.addParticipant(guild.id, userId, displayName);
      }
      this.subscribeUser(receiver, userId, displayName);
    });

    // Track members joining mid-recording
    guild.client.on('voiceStateUpdate', (oldState, newState) => {
      if (!sessionManager.has(guild.id)) return;
      if (newState.channelId === voiceChannel.id && newState.member) {
        const userId = newState.member.id;
        const displayName = newState.member.displayName;
        sessionManager.addParticipant(guild.id, userId, displayName);
        this.subscribeUser(receiver, userId, displayName);
      }
    });

    return this.audioManager;
  }

  private subscribeUser(receiver: VoiceReceiver, userId: string, displayName: string): void {
    if (this.activeDecoders.has(userId) || !this.audioManager) return;

    if (!this.audioManager.hasUserTrack(userId)) {
      this.audioManager.initUserTrack(userId, displayName);
    }

    const opusStream = receiver.subscribe(userId, {
      end: { behavior: EndBehaviorType.AfterSilence, duration: 500 },
    });

    const decoder = new prism.opus.Decoder({ rate: 48000, channels: 2, frameSize: 960 });
    const resampler = new ResampleToMono();

    this.activeDecoders.set(userId, decoder);

    opusStream.pipe(decoder).pipe(resampler);

    resampler.on('data', (pcm: Buffer) => {
      this.audioManager?.writePcmChunk(userId, pcm);
    });

    opusStream.on('end', () => {
      this.activeDecoders.delete(userId);
    });

    opusStream.on('error', () => {
      this.activeDecoders.delete(userId);
    });
  }

  private waitForReady(timeoutMs: number): Promise<void> {
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        reject(new Error(`Voice connection timed out after ${timeoutMs / 1000}s — Discord kept assigning a migrating server. Try changing the voice channel region (right-click channel → Edit Channel → Region Override).`));
      }, timeoutMs);

      const onStateChange = (_: any, newState: any) => {
        if (newState.status === VoiceConnectionStatus.Ready) {
          clearTimeout(timer);
          this.connection!.off('stateChange', onStateChange);
          resolve();
        } else if (newState.status === VoiceConnectionStatus.Destroyed) {
          clearTimeout(timer);
          this.connection!.off('stateChange', onStateChange);
          reject(new Error('Voice connection was destroyed'));
        }
      };

      this.connection!.on('stateChange', onStateChange);
    });
  }

  async stop(): Promise<AudioFile[]> {
    for (const [, decoder] of this.activeDecoders) {
      decoder.destroy();
    }
    this.activeDecoders.clear();

    await new Promise((resolve) => setTimeout(resolve, 500));

    let audioFiles: AudioFile[] = [];
    if (this.audioManager) {
      audioFiles = await this.audioManager.finalizeAll();
      this.audioManager = null;
    }

    if (this.connection) {
      try { this.connection.destroy(); } catch { /* already destroyed */ }
      this.connection = null;
    }

    return audioFiles;
  }

  isRecording(): boolean {
    return this.connection !== null;
  }
}

const recorders = new Map<string, VoiceRecorder>();

export function getRecorder(guildId: string): VoiceRecorder {
  if (!recorders.has(guildId)) {
    recorders.set(guildId, new VoiceRecorder());
  }
  return recorders.get(guildId)!;
}

export function deleteRecorder(guildId: string): void {
  recorders.delete(guildId);
}
