import { ChatInputCommandInteraction, SlashCommandBuilder, EmbedBuilder } from 'discord.js';
import { sessionManager } from '../services/sessionManager';

export const data = new SlashCommandBuilder()
  .setName('status')
  .setDescription('Show current recording status');

export async function execute(interaction: ChatInputCommandInteraction): Promise<void> {
  const guildId = interaction.guildId!;
  const session = sessionManager.get(guildId);

  if (!session) {
    await interaction.reply({ content: '💤 No active recording.', flags: 64 });
    return;
  }

  const durationMs = Date.now() - session.startedAt.getTime();
  const minutes = Math.floor(durationMs / 60000);
  const seconds = Math.floor((durationMs % 60000) / 1000);

  const embed = new EmbedBuilder()
    .setColor(0xFF0000)
    .setTitle('🔴 Recording In Progress')
    .addFields(
      { name: 'Duration', value: `${minutes}m ${seconds}s`, inline: true },
      { name: 'Participants', value: `${session.participants.size}`, inline: true },
      { name: 'Session ID', value: `\`${session.sessionId}\``, inline: false },
      { name: 'Language Mode', value: session.languageMode, inline: true },
      { name: 'Summary Style', value: session.summaryStyle, inline: true },
    )
    .setTimestamp();

  await interaction.reply({ embeds: [embed], flags: 64 });
}
