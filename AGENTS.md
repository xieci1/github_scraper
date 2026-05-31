# Codex Project Instructions

## Language

- Respond to the user in Chinese by default.
- Keep explanations concise and practical.

## Working Style

- Read relevant files before editing.
- Prefer small, focused changes over broad rewrites.
- Preserve user changes and never revert unrelated work.
- Use the existing project style before introducing new patterns.
- Explain important tradeoffs before risky changes.

## Code Quality

- Keep code simple, readable, and maintainable.
- Add comments only when they clarify non-obvious logic.
- Use structured config and parsers instead of fragile string handling when possible.
- Keep secrets out of the repository.

## Verification

- After code changes, run the most relevant test, lint, or startup command.
- For frontend changes, open the local page and visually check the result when possible.
- If verification cannot run, explain why and suggest the next best check.

## Git

- Use git to inspect changes.
- Do not run destructive git commands unless explicitly requested.
- Before large changes, summarize the intended files and behavior.

