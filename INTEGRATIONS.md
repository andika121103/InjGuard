# Using InjGuard with other AI tools

All connections use the same scanner on your computer. Nothing is uploaded, no network port is opened, and nothing in the scanned text is run or downloaded.

| AI tool | How it connects | Scans by itself? | Tested with the real program? |
| --- | --- | --- | --- |
| Claude Code | plugin | Yes: web, MCP, shell downloads, also failed calls | Yes, 2.1.358 on Linux, with a stand-in model (web tools: automated test only) |
| Codex CLI | plugin | Yes: MCP and shell downloads. Its built-in web search has no hook | Yes, 0.177.4 on Windows and 0.180.0 on Linux, with a stand-in model |
| ChatGPT desktop app, Codex IDE extension | MCP | No, only when the AI calls `scan_text` | No |
| OpenCode 2 | plugin | Yes: web, MCP, shell downloads | Yes, 2.5.1 on Windows and 2.6.7 on Linux, with a stand-in model (web tools: automated test only) |
| Antigravity | hook | Yes: web search, MCP, shell downloads | No, follows the documentation |
| Gemini CLI | hook | Yes: web, MCP, shell downloads | Yes, 0.74.1 on Linux, with a stand-in model (MCP only) |
| Copilot CLI | hook | Yes: web, MCP, shell downloads | Yes, 1.0.129 on Linux, with a stand-in model (MCP only) |
| Cursor (experimental) | hook | Scans MCP and shell downloads, but users report that Cursor may not pass the warning to the AI | No, follows the documentation |
| Claude Desktop and other apps that start local MCP servers | MCP | No, only when the AI calls `scan_text` | Server tested with the official Python MCP client 2.3.0 |
| ChatGPT and Gemini on the web or phone | not possible | No | They only reach servers on the internet or through a tunnel, and InjGuard stays on your computer |

"Scans by itself" means that the tool runs InjGuard after each call. With MCP the AI must decide to call it, so an attack can be read without a scan. Prefer the plugin or hook where there is one.

For the web apps, copy the text and scan it yourself: `injguard --file page.txt`.

## Before you start

You need Python 3.11 or later and a copy of this repository. No packages are needed.

The command `python` must work in a terminal. Many macOS and Linux systems only have `python3`: write that in the examples instead. The Claude Code, Codex, and OpenCode plugins always call `python`, so there you need a `python` command on `PATH`. If it is missing, nothing is scanned, and Copilot CLI does not tell you.

```text
git clone https://github.com/andika121103/InjGuard
```

In the examples, replace `/path/to/InjGuard` with the full path, using `/` on Windows too (`C:/tools/InjGuard`). If a configuration file already exists, add the new entry to it instead of replacing the file.

On Windows, some programs look for `python.exe` in the project folder first. If you open projects you do not trust, write the full path to Python instead of `python`.

## Codex CLI

```text
codex plugin marketplace add andika121103/InjGuard
codex plugin add injguard@injguard
```

Start Codex, run `/hooks`, then review and trust the InjGuard hook. Codex skips it until you do.

## OpenCode 2

The plugin uses the version 2 plugin API and does not work in version 1 (`opencode-ai` on npm).

Add the plugin folder to `opencode.json`:

```json
{
  "plugins": ["/path/to/InjGuard/integrations/opencode"]
}
```

## Antigravity

`~/.gemini/config/hooks.json`, or `.agents/hooks.json` in one project:

```json
{
  "injguard": {
    "PostToolUse": [
      {"hooks": [{"type": "command", "command": "python \"/path/to/InjGuard/hooks/scan_tool_output.py\"", "timeout": 60}]}
    ]
  }
}
```

Antigravity cannot show a separate warning, so InjGuard puts it in front of the unchanged result.

## Gemini CLI

Since June 18, 2026, free, Google AI Pro, and Google AI Ultra accounts use Antigravity instead. Gemini CLI still works with paid API keys and company licenses.

`~/.gemini/settings.json`:

```json
{
  "hooks": {
    "AfterTool": [
      {
        "matcher": "web_fetch|google_web_search|run_shell_command|mcp_.*",
        "hooks": [
          {"type": "command", "name": "injguard", "command": "python \"/path/to/InjGuard/hooks/scan_tool_output.py\"", "timeout": 60000}
        ]
      }
    ]
  }
}
```

## Copilot CLI

Use this file. Do not run `copilot plugin install` on this repository: it succeeds, but MCP results are then not scanned, because the plugin is written for the tool names of Claude Code.

`~/.copilot/hooks/injguard.json`:

```json
{
  "version": 1,
  "hooks": {
    "postToolUse": [
      {"type": "command", "command": "python \"/path/to/InjGuard/hooks/scan_tool_output.py\"", "timeoutSec": 60}
    ]
  }
}
```

## Cursor

`~/.cursor/hooks.json`:

```json
{
  "version": 1,
  "hooks": {
    "postToolUse": [
      {"command": "python \"/path/to/InjGuard/hooks/scan_tool_output.py\"", "timeout": 60}
    ]
  }
}
```

## MCP server

It has one tool, `scan_text`. It cannot open files or web pages.

ChatGPT desktop app: **Settings > MCP servers > Add server > STDIO**. It shares its settings with Codex, so this command does the same:

```text
codex mcp add injguard -- python /path/to/InjGuard/hooks/mcp_server.py
```

Claude Desktop (`claude_desktop_config.json`), Antigravity (`~/.gemini/config/mcp_config.json`), and most other apps:

```json
{
  "mcpServers": {
    "injguard": {"command": "python", "args": ["/path/to/InjGuard/hooks/mcp_server.py"]}
  }
}
```

To make the AI call it more often, add this to your own instructions: "Scan text from web pages, emails, and files with `scan_text` before you use it."

## Security notes

- The AI gets a warning without the flagged text, because quoting it would repeat the attack. In Claude Code, Codex, and Gemini CLI, you see the text (not in `codex exec`). The other tools have no separate message for the user.
- The hook and the MCP server write no logs and no files. The AI tool may keep its own history.
- Output above 2 million characters is scanned at both ends only, a scan stops after 40 seconds, and the warning says so. The MCP tool refuses longer text.
- If a scan fails, the output still reaches the AI, with a notice where the tool allows one. InjGuard warns; it does not block.
- An MCP server can mark its answer as an error, and the AI still reads the text. Codex and Copilot CLI do not send those answers to InjGuard. In Claude Code they are scanned. In Gemini CLI only you see the warning. In OpenCode it reaches the AI.
- In Codex, an MCP result can arrive after a wait, even in your next message. InjGuard scans it before the AI reads it, but not if the server marks it as an error.
- Very long results: Claude Code saves them to a file and gives InjGuard only the start, or nothing; you and the AI are told that not all of it was scanned. Copilot CLI cuts the text before the hook sees it, and Gemini CLI can cut off the warning to the AI, though you still see it. When the AI later opens the saved full text, that is a local file and is not scanned.
- Local file tools and shell commands without a download word such as `curl` are not scanned.
- InjGuard misses some attacks. See the results in [README.md](README.md).
