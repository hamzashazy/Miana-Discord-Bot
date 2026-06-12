import { ChatInputCommandInteraction, SlashCommandBuilder } from 'discord.js';
import axios from 'axios';
import { config } from '../config';

export const data = new SlashCommandBuilder()
  .setName('transcript')
  .setDescription('Retrieve a previous meeting transcript')
  .addStringOption((opt) =>
    opt
      .setName('session_id')
      .setDescription('The session ID to retrieve')
      .setRequired(true)
  );

export async function execute(interaction: ChatInputCommandInteraction): Promise<void> {
  await interaction.deferReply({ flags: 64 });

  const sessionId = interaction.options.getString('session_id', true);

  try {
    const response = await axios.get(
      `${config.api.baseUrl}/sessions/${sessionId}/summary`,
      { headers: { 'x-internal-secret': config.api.internalSecret } }
    );

    const data = response.data;
    await interaction.editReply(
      `**Session:** \`${sessionId}\`\n**Status:** ${data.status}\n\nUse the download links from the original post to retrieve full files.`
    );
  } catch (err: any) {
    if (err.response?.status === 404) {
      await interaction.editReply(`❌ Session \`${sessionId}\` not found.`);
    } else {
      await interaction.editReply('❌ Failed to retrieve transcript. Check the session ID.');
    }
  }
}
