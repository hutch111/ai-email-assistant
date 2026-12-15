# Mailroom — AI Email Assistant

A standalone LangChain/LangGraph web application that demonstrates dynamic authentication, tool permissions and human-in-the-loop review of an email draft. Built as an original extension of the LangChain Academy Introduction to LangChain Python Module 3 email assistant exercise.

**This is a sandbox, not an email integration.** Three fictional messages are included; the send tool records simulated sends in memory only. No real inbox, Gmail, SMTP or messaging service is connected.

## Preview

![Mailroom: inbox and approval checkpoint](docs/live-preview.png)

## Highlights

- Live AI model with a responsive, dependency-free browser interface.
- Tools and system prompts change according to conversation authentication state.
- A checkpointed draft pauses for explicit human approval or rejection.
- Exact approved draft guard: an altered, unapproved, or repeated send cannot be recorded.
- Isolated in-memory sessions and simulated outboxes.
- Server-side provider keys; no real email credentials entered or transmitted.

## Quick start

Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/hutch111/ai-email-assistant.git
cd ai-email-assistant
uv sync
cp .env.example .env
```

Open .env locally and add your own OpenAI API key. Set EMAIL_AGENT_MODEL to a compatible tool-calling model available to your account. The default is gpt-5.4-nano, used during the live smoke test. An Anthropic model can be configured instead with an Anthropic provider model ID and API key. API calls can incur provider charges.

```bash
uv run python -m email_assistant.server
```

Open http://127.0.0.1:8767. Sign in with the **fictional** credentials prefilled in the interface: demo@example.com / demo-pass-123. Read the inbox or use the “Draft a reply to Jamie” shortcut. Review the exact recipient, subject and body, then approve or reject. Approval adds the simulated message to your outbox.

## Agent architecture

```text
Browser UI -> local HTTP API -> isolated MailSession
                                    |
                         LangGraph checkpoint/thread
                                    |
                   dynamic model prompt & tool middleware
                     /                              \
          unauthenticated                      authenticated
           authenticate                   check_inbox / send_email
                                                   |
                                      human-in-the-loop interrupt
                                                   |
                                    reject / approve exact draft
                                                   |
                                         simulated outbox only
```

## Tests

```bash
uv run python -m unittest discover -s tests -v
# With a configured server running, tests using the live model:
uv run python scripts/smoke_test.py
```

The live smoke test verifies unauthorized access, failed and successful authentication, inbox retrieval, a paused draft, rejection, approval, replay protection and isolated sessions. Unit tests cover the tool-level guards without API calls.

## Project structure

- email_assistant/agent.py — LangChain agent, dynamic middleware and scoped sandbox tools
- email_assistant/server.py — local API, session management and static assets
- email_assistant/web/ — responsive HTML, CSS and JavaScript
- tests/ — offline unit tests
- scripts/smoke_test.py — opt-in live API smoke test

## Limitations and safety

This is an educational local-only demo, not production authentication or email delivery software. The credentials and inbox are fictional; do not enter actual credentials or confidential email text. Model requests are sent to your selected provider; optional tracing may also record them. The server binds to loopback by default, state is in memory and resets with the server. Real-world deployment would need identity management, OAuth, hardened authorization, persistent state, audit logs, rate limiting and separate send infrastructure. No LLM can be relied on alone as a security boundary.

## Acknowledgments

Inspired by the LangChain Academy foundations course. Mailroom is a separate implementation with original application design and additional safety checks.
