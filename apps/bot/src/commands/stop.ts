import { ChatInputCommandInteraction, SlashCommandBuilder } from 'discord.js';
import { Queue } from 'bullmq';
import { sessionManager } from '../services/sessionManager';
import { getRecorder, deleteRecorder } from '../voice/recorder';
import { postProcessingStarted } from '../services/discordNotifier';
import { config } from '../config';
import { JOB_QUEUE_NAME } from '../constants';
import { TranscriptionJob } from '../types';

export const data = new SlashCommandBuilder()
  .setName('stop')
  .setDescription('Stop the current recording and begin transcription');

export async function execute(interaction: ChatInputCommandInteraction): Promise<void> {
  await interaction.deferReply();

  const guildId = interaction.guildId!;

  if (!sessionManager.has(guildId)) {
    await interaction.editReply('⚠️ No active recording found. Use `/record` to start one.');
    return;
  }

  const session = sessionManager.end(guildId)!;
  const recorder = getRecorder(guildId);

  try {
    await interaction.editReply('⏹️ Stopping recording...');
    const audioFiles = await recorder.stop();
    deleteRecorder(guildId);

    if (audioFiles.length === 0) {
      await interaction.editReply('⚠️ No audio was captured. The recording may have been too short.');
      return;
    }

    // Enqueue transcription job
    const queue = new Queue<TranscriptionJob>(JOB_QUEUE_NAME, {
      connection: { url: config.redis.url },
    });

    const job: TranscriptionJob = {
      session_id: session.sessionId,
      audio_files: audioFiles,
      language_mode: session.languageMode,
      summary_style: session.summaryStyle,
      guild_id: guildId,
      voice_channel_id: session.voiceChannelId,
      text_channel_id: session.textChannelId,
      started_by_user_id: session.startedByUserId,
      started_at: session.startedAt.toISOString(),
    };

    await queue.add('process-recording', job, {
      attempts: 3,
      backoff: { type: 'exponential', delay: 10000 },
    });

    await queue.close();

    await postProcessingStarted(interaction.client, session.textChannelId);
    await interaction.editReply(
      `✅ Recording saved! Processing started.\nSession ID: \`${session.sessionId}\`\nParticipants: ${session.participants.size}`
    );
  } catch (err) {
    deleteRecorder(guildId);
    console.error('Failed to stop recording:', err);
    await interaction.editReply('❌ An error occurred while stopping the recording.');
  }
}
