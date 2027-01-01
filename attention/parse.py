"""Read AI markers, reviewers and bots out of commit metadata."""
import re

_TOOL = (r"\b(claude|copilot|cursor|cursoragent|codex|gemini|devin|openai|opencode|anthropic"
         r"|grok|windsurf|aider|jules|chatgpt|gpt-\d)\b")
# Unindented lines only: indented ones are quoted from imported commits.
_AI = re.compile(
    r"^assisted-by:[ \t]*\S"  # in Node's history this line always names an AI
    r"|^(co-authored-by|made-with|generated-by|co-developed-by):.*" + _TOOL +
    r"|^\W*generated with .*" + _TOOL +
    r"|^claude-session:",
    re.I | re.M)
_REVIEWER = re.compile(r"^reviewed-by:[ \t]*([^<\r\n]*?)[ \t]*(?:<([^>\r\n]*)>.*)?\r?$", re.I | re.M)
_BOT = re.compile(r"\bbot\b", re.I)


def is_ai_tagged(message: str) -> bool:
    return bool(_AI.search(message))


def reviewers(message: str) -> list[tuple[str, str]]:
    return [(n, e) for n, e in _REVIEWER.findall(message) if n or e]


def is_bot(name: str, email: str) -> bool:
    return bool(_BOT.search(name) or _BOT.search(email.split("@")[0]))
