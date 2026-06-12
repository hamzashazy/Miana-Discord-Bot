import { Client, TextChannel, EmbedBuilder } from 'discord.js';
import { MAX_DISCORD_MESSAGE_LENGTH, TRANSCRIPT_CHUNK_SIZE } from '../constants';

export async function postRecordingStarted(
  client: Client,
  textChannelId: string,
  voiceChannelName: string,
  sessionId: string,
): Promise<void> {
  const channel = await client.channels.fetch(textChannelId) as TextChannel;
  const embed = new EmbedBuilder()
    .setColor(0xFF0000)
    .setTitle('🔴 Recording Started')
    .setDescription(
      `Recording started in **#${voiceChannelName}**.\n\n` +
      `By continuing to speak, participants acknowledge this meeting is being recorded and transcribed.`
    )
    .addFields(
      { name: 'Session ID', value: `\`${sessionId}\``, inline: true },
      { name: 'Stop Recording', value: 'Run `/stop` when done', inline: true }
    )
    .setTimestamp();
  await channel.send({ embeds: [embed] });
}

export async function postProcessingStarted(
  client: Client,
  textChannelId: string,
): Promise<void> {
  const channel = await client.channels.fetch(textChannelId) as TextChannel;
  await channel.send('⏳ Recording stopped. Processing transcript now. I\'ll post the notes here when done.');
}

export async function postTranscriptResult(
  client: Client,
  textChannelId: string,
  sessionId: string,
  notesMarkdown: string,
  attachmentPaths: { md?: string; txt?: string; json?: string },
): Promise<void> {
  const channel = await client.channels.fetch(textChannelId) as TextChannel;

  const embed = new EmbedBuilder()
    .setColor(0x00FF00)
    .setTitle('✅ Meeting Notes Ready')
    .setDescription(`Session \`${sessionId}\` has been processed.`)
    .setTimestamp();

  await channel.send({ embeds: [embed] });

  // Post notes in chunks if too long
  const chunks = splitIntoChunks(notesMarkdown, TRANSCRIPT_CHUNK_SIZE);
  for (const chunk of chunks) {
    await channel.send(`\`\`\`markdown\n${chunk}\n\`\`\``);
  }

  // Send file attachments
  const files: string[] = [];
  if (attachmentPaths.md) files.push(attachmentPaths.md);
  if (attachmentPaths.txt) files.push(attachmentPaths.txt);
  if (attachmentPaths.json) files.push(attachmentPaths.json);

  if (files.length > 0) {
    await channel.send({ content: '📎 Download files:', files });
  }
}

export async function postError(
  client: Client,
  textChannelId: string,
  message: string,
): Promise<void> {
  const channel = await client.channels.fetch(textChannelId) as TextChannel;
  const embed = new EmbedBuilder()
    .setColor(0xFF6B6B)
    .setTitle('❌ Error')
    .setDescription(message)
    .setTimestamp();
  await channel.send({ embeds: [embed] });
}

function splitIntoChunks(text: string, size: number): string[] {
  const chunks: string[] = [];
  let i = 0;
  while (i < text.length) {
    chunks.push(text.slice(i, i + size));
    i += size;
  }
  return chunks;
}
