import { ChatInputCommandInteraction, SlashCommandBuilder } from 'discord.js';
import axios from 'axios';
import { config } from '../config';

export const data = new SlashCommandBuilder()
  .setName('delete')
  .setDescription('Delete audio and transcript for a session')
  .addStringOption((opt) =>
    opt
      .setName('session_id')
      .setDescription('The session ID to delete')
      .setRequired(true)
  );

export async function execute(interaction: ChatInputCommandInteraction): Promise<void> {
  await interaction.deferReply({ flags: 64 });

  const sessionId = interaction.options.getString('session_id', true);

  try {
    await axios.delete(
      `${config.api.baseUrl}/sessions/${sessionId}`,
      { headers: { 'x-internal-secret': config.api.internalSecret } }
    );

    await interaction.editReply(`✅ Session \`${sessionId}\` has been deleted. All audio and transcript data removed.`);
  } catch (err: any) {
    if (err.response?.status === 404) {
      await interaction.editReply(`❌ Session \`${sessionId}\` not found.`);
    } else {
      await interaction.editReply('❌ Failed to delete session. Check the session ID or try again.');
    }
  }
}
