# Security Policy

These labs provision real Azure resources, authenticate against Azure AD, and — in lab-02 — emit to
real Teams channels and GitHub repositories. They are **teaching material meant for throwaway
environments**, not production. Please follow the practices below and report anything sensitive
responsibly.

## Reporting a vulnerability

If you find a security issue in the prompts, scripts, or documentation — for example a prompt that
would lead a participant to commit a secret, weaken auth, or grant excessive privilege — **do not
open a public issue.**

- Email **jd.ramkumar@gmail.com** with a clear description, the lab and prompt/step involved, and (if
  relevant) a suggested fix.
- Please allow a reasonable time for a response and a fix before any public disclosure.

For vulnerabilities in upstream dependencies (Azure SDKs, Microsoft Agent Framework, scikit-learn,
MCP libraries), report to the respective project; we'll bump guidance here once a fix is available.

## Secrets & credentials

- **Never commit `.env`.** Provisioning writes a real `.env` containing connection strings, resource
  ids, and (lab-02) a Teams webhook URL and a GitHub PAT. It is git-ignored — keep it that way. Only
  `.env.example` templates are tracked.
- **No API keys.** Authentication to Azure is **AAD via `DefaultAzureCredential`** (`az login`).
  **Never** introduce `OPENAI_API_KEY` or any Azure key into a prompt, `.env`, or notebook — the
  agents force Azure routing, and a stray key risks calling public OpenAI.
- **Least privilege.** Grant yourself only **`Cognitive Services OpenAI User`** for data-plane
  access. Don't hand out broader roles to make a lab "just work."
- **Rotate and scope tokens.** The lab-02 GitHub PAT should be **fine-grained**, limited to
  **Issues: read+write** on a **repo you control**, and revoked when you're done. Treat the Teams
  webhook URL as a secret — anyone with it can post to the channel.
- If you suspect a secret was committed, **rotate it immediately** (revoke the PAT, recycle the
  webhook, regenerate keys) and scrub it from history.

## Blast radius — these labs touch the real world

- **lab-02 emits for real every run** (a Teams card *and* a GitHub issue). Use a **throwaway channel
  and repo** for rehearsals and close stray issues afterward. Don't point `notify-mcp` at a
  production channel or a repo people actually triage.
- **Provisioning creates billable resources.** Use a non-production subscription/resource group. The
  default resource group is `rg-aiops-labs` — keep lab resources isolated so teardown is clean.
- **MCP tools are read-only by design** (telemetry, topology, deployments). Keep them that way; the
  human-in-the-loop gate exists so agents *diagnose* and a person *decides*. Don't add
  state-changing tools without strong gating.

## Cleanup

Tear down when finished so nothing lingers or bills:

```powershell
pwsh provision/99_teardown.ps1            # removes the resource group (with confirmation)
pwsh provision/99_teardown.ps1 -PurgeOpenAI   # also purges the soft-deleted OpenAI account
```

Then revoke the lab-02 GitHub PAT and remove/disable the Teams webhook flow.

## Supported versions

This is evolving lab material; security-relevant fixes are applied to the latest version on the
default branch. There are no long-term support branches — always work from the latest prompts.

## Scope

In scope: the prompts, PowerShell provisioning, `.env.example` templates, notebooks, and docs in this
repository. Out of scope: third-party services (Azure, GitHub, Microsoft Teams) and code that a
participant generates and modifies locally — though we welcome reports of prompts that *steer*
participants toward insecure generated code.
