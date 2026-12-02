# Set up the Codex page

TinyBox reads ChatGPT quota from the Codex CLI on the computer running the bridge. For a Windows bridge, run these steps in Windows PowerShell under the same account that launches TinyBox.

1. Install the CLI using the [official Windows instructions](https://github.com/openai/codex#installing-and-running-codex-cli). If you already have Node.js and npm, you can run `npm install -g @openai/codex`.
2. Open a new PowerShell window. Check that the CLI is available, then sign in to your ChatGPT account.

   ```powershell
   codex --version
   codex login
   codex login status
   ```

3. Keep `"codex"` in `backend/config.json` under `screens`. From the TinyBox folder, use the same Python environment as the bridge to check the connection.

   ```powershell
   python backend/codex_usage.py
   ```

   The check prints the CLI path and quota lines, or a message explaining what to check.

If TinyBox reports **CLI missing**, run `where.exe codex` to find the executable. If necessary, put its full path in the project root `.env`, then restart the bridge.

```dotenv
TINYBOX_CODEX_BIN="C:/Tools/Codex/codex.exe"
```

Replace the example with your actual `codex.exe` or `codex.cmd` path. TinyBox also checks the standard per-user Windows installer directory when the CLI is missing from its PATH. For **Usage unknown** or **No quota data**, verify ChatGPT sign-in with `codex login status` and check that the installed CLI supports `codex app-server --help`. [Codex authentication](https://developers.openai.com/codex/auth)

The bridge checks quota every 60 seconds while the page is visible by default. Set `codex.refresh_seconds` in `backend/config.json` to change the interval. `screen_refresh_seconds.codex` controls how often the screen is resent. The bottom-left button requests an immediate check when Codex is on screen.
