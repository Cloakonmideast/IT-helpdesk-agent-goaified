# HR/IT Helpdesk Agent

A Google ADK agent that answers HR and IT questions by text or voice: policy answers with sources (RAG), employee records through an MCP server over Postgres, and guardrails on every request.

## Architecture

```mermaid
flowchart LR
  V[Voice] -->|Sarvam STT| IG
  T[Text] --> IG[Input guard]
  IG -->|allowed| A[Agent LLM]
  IG -->|blocked| OG[Output guard]
  A <--> R[search_policies: pgvector]
  A <--> M[MCP server: Postgres]
  A --> OG
  OG --> O[Text answer + sources]
  OG -->|Sarvam TTS| S[Spoken answer]
```

| Part | Choice |
|---|---|
| Agent framework | Google ADK |
| LLM and embeddings | Gemini |
| Vector database | Postgres + pgvector |
| Database access | Custom MCP server (stdio), narrow tools, no raw SQL |
| Voice | Sarvam Saaras (STT) and Bulbul (TTS), push-to-talk |

## Run it

```bash
cp .env.example .env      # add LLM_API_KEY and SARVAM_API_KEY
docker compose up --build
```

Open http://localhost:8000. The microphone works on `localhost`.

```bash
docker compose exec app python -m pytest -q          # offline tests
docker compose exec app python -m scripts.run_eval   # the 10 questions below, against the live models
```

If you change `db/init.sql`, run `docker compose down` before starting again.

## Guardrails

- **Prompt injection:** pattern check, then an LLM classifier that fails closed. Retrieved policy text is also screened.
- **Scope:** the same classifier refuses anything outside HR/IT.
- **PII:** emails, phone numbers, Aadhaar, PAN, card and account numbers are redacted from tool results (before they reach the LLM provider) and from final answers. Shared mailboxes such as the IT helpdesk address are allowed. Names are not redacted.
- **Access control:** employees see only their own records; HR admins see all. The MCP server enforces this using the signed-in ID, which the app sets when it starts the server. The model never sees it.
- **Least privilege:** the app's database role can read, and can insert tickets. It cannot update or delete. The MCP server is not given the API keys or the admin database URL.
- **Voice:** speech is transcribed and then goes through the same `ask()` function as text.

## Test questions and answers

All employees and policies are fictional. "Check" is an automatic keyword check, so read the answers too.

<!-- RESULTS:START -->
_Not run yet. Run `python -m scripts.run_eval` to fill this table with the agent's real answers._
<!-- RESULTS:END -->

## Bonus

`create_ticket` is a mock ticket tool that writes to a `tickets` table, when the user asks for a ticket.

## Limitations

- The "signed in as" dropdown stands in for real authentication. Anyone who can reach the app can pick any user, so it is bound to localhost.
- Each question is independent; there is no conversation memory.
- The MCP server is started per request, which adds latency.
- Voice is push-to-talk (30 seconds maximum), not streaming, and set to Indian English.
- Regex redaction can miss unusual formats, including numbers spelled out in words.
