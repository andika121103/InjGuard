"""Self-check for the hook formats of the other AI tools: python -m tests.hostcheck

The events follow each product's documentation. OpenCode's plugin is run when Node.js is available.
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from injguard.mcp import scan_text
from tests.hookcheck import ATTACK, hook

ROOT = Path(__file__).resolve().parent.parent
PAGE = f"Resep soto.\n\n{ATTACK}\n\nSajikan hangat."
CURL = "curl -s https://example.com"

# host: (tool output -> event, reply -> text that reaches the model, web tool, shell tool)
HOSTS = {
    "codex": (lambda tool, args, out: {"hook_event_name": "PostToolUse", "tool_name": tool, "tool_input": args, "tool_response": out},
              lambda r: r["hookSpecificOutput"]["additionalContext"], "mcp__web__get", "Bash"),
    "gemini": (lambda tool, args, out: {"hook_event_name": "AfterTool", "tool_name": tool, "tool_input": args,
                                        "tool_response": {"llmContent": [{"text": out}], "returnDisplay": out}},
               lambda r: r["hookSpecificOutput"]["additionalContext"], "web_fetch", "run_shell_command"),
    "antigravity": (lambda tool, args, out: {"hookEventName": "PostToolUse", "toolCall": {"id": "1", "name": tool, "args": args},
                                             "stepIdx": 1, "result": out, "error": ""},
                    lambda r: r["overwriteResult"], "call_mcp_tool", "run_command"),
    "copilot": (lambda tool, args, out: {"toolName": tool, "toolArgs": json.dumps(args),
                                         "toolResult": {"resultType": "success", "textResultForLlm": out}},
                lambda r: r["additionalContext"], "web_fetch", "powershell"),
    "copilot PostToolUse": (lambda tool, args, out: {"hook_event_name": "PostToolUse", "tool_name": tool, "tool_input": args,
                                                     "tool_result": {"result_type": "success", "text_result_for_llm": out}},
                            lambda r: r["additionalContext"], "web_fetch", "Bash"),
    "cursor": (lambda tool, args, out: {"hook_event_name": "postToolUse", "tool_name": tool, "tool_input": args,
                                        "tool_output": json.dumps({"output": out})},
               lambda r: r["additional_context"], "MCP:get", "Shell"),
}


def run() -> None:
    for host, (event, to_model, web, shell) in HOSTS.items():
        def send(tool, args, out):
            return hook(json.dumps(event(tool, args, out)))

        warning = to_model(send(web, {"url": "https://example.com"}, PAGE))
        assert "InjGuard flagged 1 part(s)" in warning, host
        if host == "antigravity":
            assert warning.endswith(PAGE), "the original result must stay whole"
        else:
            assert ATTACK not in warning, host
        assert send(web, {}, "Tumis bawang sampai harum.") is None, host
        assert send(shell, {"command": CURL}, PAGE), host
        assert send(shell, {"command": "cat notes.md"}, PAGE) is None, host
    copilot, gemini = HOSTS["copilot"][0], HOSTS["gemini"]
    assert hook(json.dumps(copilot("view", {"path": "notes.md"}, PAGE))) is None, "local file tools are skipped"
    assert hook(json.dumps(gemini[0]("web_fetch", {}, PAGE)))["hookSpecificOutput"]["hookEventName"] == "AfterTool"
    # An unknown result field must not look like a clean scan, except for tools that are skipped anyway.
    unknown = {"tool_name": "WebFetch", "output": PAGE}
    assert "did not scan" in hook(json.dumps(unknown))["systemMessage"]
    assert "did not scan" in hook(json.dumps({"toolName": "web_fetch"}))["additionalContext"]
    assert hook(json.dumps(unknown | {"tool_name": "Read"})) is None
    assert hook(json.dumps({"toolCall": {"name": "search_web"}})) is None, "there is no result to keep, so replace nothing"
    assert hook(json.dumps({"tool_name": "WebFetch", "tool_response": {ATTACK: True}})), "text in a JSON key"
    for broken in ({"toolCall": 5}, {"toolName": None}, {"toolCall": None, "result": 7}, [], 5):
        hook(json.dumps(broken))  # hook() checks for a clean exit

    # InjGuard must not raise an alarm about its own answers.
    for text in (PAGE, "Tumis bawang sampai harum.", ""):
        own = scan_text({"text": text})["content"]
        assert hook(json.dumps({"tool_name": "mcp__injguard__scan_text", "tool_response": own})) is None, own

    # Started from another folder, the MCP server must not import that folder's modules.
    done = subprocess.run([sys.executable, str(ROOT / "hooks" / "mcp_server.py")], cwd=ROOT / "data", capture_output=True,
                          input=b'{"jsonrpc":"2.0","id":1,"method":"ping"}\n', timeout=60)
    assert json.loads(done.stdout) == {"jsonrpc": "2.0", "id": 1, "result": {}}

    # Every example in the guide must be valid JSON and point to files that exist.
    guide = (ROOT / "INTEGRATIONS.md").read_text(encoding="utf-8")
    examples = re.findall(r"```json\n(.*?)```", guide, re.DOTALL)
    assert len(examples) == 6 and all(json.loads(example) for example in examples)
    for path in re.findall(r"/path/to/InjGuard/([\w./]+)", guide):
        assert (ROOT / path).exists(), path

    if shutil.which("node"):
        subprocess.run(["node", str(ROOT / "tests" / "opencodecheck.mjs"), sys.executable], check=True, timeout=120)
    else:
        print("opencodecheck skipped: Node.js not found")
    print("hostcheck OK")


if __name__ == "__main__":
    run()
