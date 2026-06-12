import 'dotenv/config';
import { REST, Routes } from 'discord.js';
import { config } from './config';
import * as record from './commands/record';
import * as stop from './commands/stop';
import * as status from './commands/status';
import * as transcript from './commands/transcript';
import * as deleteCmd from './commands/delete';

const commands = [
  record.data.toJSON(),
  stop.data.toJSON(),
  status.data.toJSON(),
  transcript.data.toJSON(),
  deleteCmd.data.toJSON(),
];

const rest = new REST().setToken(config.discord.token);

(async () => {
  try {
    console.log('Registering slash commands...');

    if (config.discord.guildId) {
      // Guild-specific (instant update for dev)
      await rest.put(
        Routes.applicationGuildCommands(config.discord.clientId, config.discord.guildId),
        { body: commands },
      );
      console.log(`Registered ${commands.length} commands to guild ${config.discord.guildId}`);
    } else {
      // Global (up to 1 hour propagation)
      await rest.put(
        Routes.applicationCommands(config.discord.clientId),
        { body: commands },
      );
      console.log(`Registered ${commands.length} commands globally`);
    }
  } catch (err) {
    console.error('Failed to register commands:', err);
    process.exit(1);
  }
})();
