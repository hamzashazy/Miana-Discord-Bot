import {
  ChatInputCommandInteraction,
  SlashCommandBuilder,
  GuildMember,
  VoiceChannel,
  ChannelType,
} from 'discord.js';
import { v4 as uuidv4 } from 'uuid';
import { sessionManager } from '../services/sessionManager';
import { getRecorder, deleteRecorder } from '../voice/recorder';
import { postRecordingStarted } from '../services/discordNotifier';
import { LanguageMode, SummaryStyle } from '../types';

export const data = new SlashCommandBuilder()
  .setName('record')
  .setDescription('Start recording the current voice channel')
  .addStringOption((opt) =>
    opt
      .setName('language')
      .setDescription('Language mode (default: auto)')
      .addChoices(
        { name: 'Auto-detect', value: 'auto' },
        { name: 'English', value: 'english' },
        { name: 'Urdu', value: 'urdu' },
        { name: 'Mixed (Urdu/English)', value: 'mixed' },
      )
  )
  .addStringOption((opt) =>
    opt
      .setName('summary_style')
      .setDescription('Summary style (default: detailed)')
      .addChoices(
        { name: 'Detailed', value: 'detailed' },
        { name: 'Short', value: 'short' },
        { name: 'Executive', value: 'executive' },
      )
  )
  .addBooleanOption((opt) =>
    opt.setName('private').setDescription('Keep notes private (DM only) — default: false')
  );

export async function execute(interaction: ChatInputCommandInteraction): Promise<void> {
  const interactionAge = Date.now() - interaction.createdTimestamp;
  console.log(`[record] Interaction age: ${interactionAge}ms`);

  // Drop interactions older than 2.5s — they're from a previous bot instance and already expired
  if (interactionAge > 2500) {
    console.log(`[record] Skipping stale interaction`);
    return;
  }

  try {
    await interaction.deferReply();
  } catch (err: any) {
    if (err?.code === 10062) {
      console.log('[record] deferReply failed (interaction expired in transit), skipping');
      return;
    }
    throw err;
  }

  const guildId = interaction.guildId!;
  const member = interaction.member as GuildMember;

  if (sessionManager.has(guildId)) {
    await interaction.editReply('⚠️ A recording is already in progress. Run `/stop` first.');
    return;
  }

  const voiceState = member.voice;
  if (!voiceState.channel || voiceState.channel.type !== ChannelType.GuildVoice) {
    await interaction.editReply('❌ You must be in a voice channel to start recording.');
    return;
  }

  const voiceChannel = voiceState.channel as VoiceChannel;
  const languageMode = (interaction.options.getString('language') ?? 'auto') as LanguageMode;
  const summaryStyle = (interaction.options.getString('summary_style') ?? 'detailed') as SummaryStyle;
  const sessionId = uuidv4();

  const session = {
    sessionId,
    guildId,
    voiceChannelId: voiceChannel.id,
    textChannelId: interaction.channelId,
    startedByUserId: member.id,
    languageMode,
    summaryStyle,
    startedAt: new Date(),
    participants: new Map<string, string>(),
  };

  sessionManager.start(session);

  try {
    const recorder = getRecorder(guildId);
    await recorder.start(interaction.guild!, voiceChannel, sessionId);

    await postRecordingStarted(
      interaction.client,
      interaction.channelId,
      voiceChannel.name,
      sessionId,
    );

    await interaction.editReply(`✅ Recording started! Session ID: \`${sessionId}\``);
  } catch (err: any) {
    sessionManager.end(guildId);
    // Clean up the voice connection so the next /record attempt works
    try { getRecorder(guildId).stop(); } catch { /* ignore */ }
    deleteRecorder(guildId);
    console.error('Failed to start recording:', err);
    const detail = err?.message ?? String(err);
    await interaction.editReply(`❌ Failed to join voice channel: \`${detail}\`\n\nMake sure the bot has **Connect** and **Speak** permissions in the voice channel.`);
  }
}
