import 'dotenv/config';
import {
  Client,
  GatewayIntentBits,
  Partials,
  Collection,
  ChatInputCommandInteraction,
  Events,
  REST,
  Routes,
} from 'discord.js';
import { config } from './config';
import * as record from './commands/record';
import * as stop from './commands/stop';
import * as status from './commands/status';
import * as transcript from './commands/transcript';
import * as deleteCmd from './commands/delete';
import { postTranscriptResult, postError } from './services/discordNotifier';
import { Worker } from 'bullmq';
import { JOB_QUEUE_NAME } from './constants';

interface Command {
  data: { name: string; toJSON(): unknown };
  execute(interaction: ChatInputCommandInteraction): Promise<void>;
}

const commands = new Collection<string, Command>();
const allCommands: Command[] = [record, stop, status, transcript, deleteCmd];
for (const cmd of allCommands) {
  commands.set(cmd.data.name, cmd);
}

const client = new Client({
  intents: [
    GatewayIntentBits.Guilds,
    GatewayIntentBits.GuildVoiceStates,
    GatewayIntentBits.GuildMessages,
  ],
  partials: [Partials.Channel],
});

client.once(Events.ClientReady, async (c) => {
  console.log(`✅ Logged in as ${c.user.tag}`);
  startResultListener();
});

client.on(Events.InteractionCreate, async (interaction) => {
  if (!interaction.isChatInputCommand()) return;

  const command = commands.get(interaction.commandName);
  if (!command) return;

  try {
    await command.execute(interaction);
  } catch (err: any) {
    if (err?.code === 10062) return; // Interaction expired in transit — already handled gracefully
    console.error(`Error executing /${interaction.commandName}:`, err);
    try {
      const msg = { content: '❌ An error occurred while executing this command.', flags: 64 };
      if (interaction.replied || interaction.deferred) {
        await interaction.followUp(msg);
      } else {
        await interaction.reply(msg);
      }
    } catch {
      // Interaction already expired or acknowledged — ignore
    }
  }
});

// Prevent unhandled error events from crashing the process
client.on(Events.Error, (err) => {
  console.error('Discord client error:', err.message);
});

// Listen for completed transcription jobs posted back by the worker via Redis pub/sub
function startResultListener(): void {
  // The worker publishes results back here after completing a job
  // We use a dedicated BullMQ worker listening to a "results" queue
  const resultsWorker = new Worker(
    'transcription-results',
    async (job) => {
      const { session_id, text_channel_id, notes_markdown, attachment_paths, error } = job.data;

      if (error) {
        await postError(client, text_channel_id, `Processing failed for session \`${session_id}\`: ${error}`);
        return;
      }

      await postTranscriptResult(client, text_channel_id, session_id, notes_markdown, attachment_paths);
    },
    {
      connection: { url: config.redis.url },
      concurrency: 5,
    }
  );

  resultsWorker.on('failed', (job, err) => {
    console.error(`Results worker failed job ${job?.id}:`, err);
  });

  console.log('📬 Listening for transcription results...');
}

client.login(config.discord.token);
