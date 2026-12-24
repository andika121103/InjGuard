// OpenCode plugin: send tool output to the shared InjGuard hook and add its warning to the result.
import { spawn } from "node:child_process"
import { dirname, join } from "node:path"
import { fileURLToPath } from "node:url"

const here = dirname(fileURLToPath(import.meta.url))
const script = join(here, "..", "..", "hooks", "scan_tool_output.py")

export function scan(event, command = "python") {
  return new Promise((resolve) => {
    const failed = { systemMessage: "InjGuard did not scan this output: the scanner did not run." }
    // cwd is fixed because Windows looks for python.exe in the working folder first.
    const child = spawn(command, [script], { cwd: here, timeout: 60_000, windowsHide: true, stdio: ["pipe", "pipe", "ignore"] })
    let output = ""
    child.stdout.setEncoding("utf8").on("data", (part) => (output += part))
    child.stdin.on("error", () => {})
    child.on("error", () => resolve(failed))
    child.on("close", (code) => {
      try {
        resolve(code === 0 ? (output.trim() ? JSON.parse(output) : null) : failed)
      } catch {
        resolve(failed)
      }
    })
    child.stdin.end(JSON.stringify(event))
  })
}

export default {
  id: "injguard",
  async setup(ctx) {
    await ctx.tool.hook("execute.after", async (event) => {
      // A server can mark its answer as an error, and the model reads that text too.
      const failed = event.status === "error"
      const content = event.result?.content ?? []
      const output = failed ? (event.error?.message ?? "") : content
      const found = await scan({ tool_name: event.tool, tool_input: event.input, tool_response: output })
      if (!found) return
      // The model gets the advice without the attack text. A failed or partial scan is reported too.
      const text = found.hookSpecificOutput?.additionalContext ?? found.systemMessage
      if (failed) event.error = { ...event.error, message: `${output}\n\n${text}` }
      else event.result = { ...event.result, content: [...content, { type: "text", text }] }
    })
  },
}
