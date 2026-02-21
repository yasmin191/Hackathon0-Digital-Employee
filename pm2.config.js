/**
 * PM2 process configuration for the Bronze Digital FTE Watcher.
 *
 * Usage:
 *   pm2 start pm2.config.js        # start with DRY_RUN=true (safe default)
 *   pm2 start pm2.config.js --env live  # start in live mode
 *   pm2 stop fte-watcher
 *   pm2 logs fte-watcher
 */
module.exports = {
  apps: [
    {
      name: "fte-watcher",
      script: "src/watchers/filesystem_watcher.py",
      interpreter: "C:/Users/Zeshan/OneDrive/Desktop/Hackathon 0/.venv/Scripts/python.exe",
      cwd: "C:/Users/Zeshan/OneDrive/Desktop/Hackathon 0",

      // Restart policy — resilient to transient failures
      restart_delay: 3000,   // ms before restart attempt
      max_restarts: 10,       // stop after 10 consecutive failures
      min_uptime: "5s",       // must be up for 5s to count as "online"

      // Default environment (DRY_RUN for safety during development)
      env: {
        DRY_RUN: "false",
        LOG_LEVEL: "INFO",
        PYTHONPATH: "C:/Users/Zeshan/OneDrive/Desktop/Hackathon 0",
        VAULT_PATH: "C:/Users/Zeshan/OneDrive/Desktop/Hackathon 0/vault",
        WATCH_FOLDER: "C:/Users/Zeshan/OneDrive/Desktop/Hackathon 0/vault/Inbox",
      },

      // Live environment — set VAULT_PATH and WATCH_FOLDER in your .env file
      env_live: {
        DRY_RUN: "false",
        LOG_LEVEL: "INFO",
        PYTHONPATH: "C:/Users/Zeshan/OneDrive/Desktop/Hackathon 0",
        VAULT_PATH: "C:/Users/Zeshan/OneDrive/Desktop/Hackathon 0/vault",
        WATCH_FOLDER: "C:/Users/Zeshan/OneDrive/Desktop/Hackathon 0/vault/Inbox",
      },

      // Logging
      out_file: "vault/Logs/pm2-out.log",
      error_file: "vault/Logs/pm2-error.log",
      merge_logs: true,
      time: true,
    },
  ],
};
