# Renewal Desk — LangGraph + Salesforce + Swytchcode

An agent that works through Salesforce renewal deals. Gemini proposes a discount for each deal, and Swytchcode's policy layer decides what actually reaches Salesforce:

| Proposed discount | What happens |
|---|---|
| 20% or less | Applied straight away |
| 21% to 40% | Held until a manager approves in Slack, then applied |
| Above 40% | Blocked. The call never reaches Salesforce |

The discount rules are not in the agent code. They live in `.swytchcode/integrations/policies.json`, so a limit can be changed without touching the agent.

Built with LangGraph and Swytchcode. Every Salesforce call goes through `swy exec`, and the agent reads the exit code (`0` done, `6` blocked by policy, `7` waiting for approval).

---

## Prerequisites

- Python 3.9+
- Swytchcode CLI: `npm install -g swytchcode` (version 2.28.3 or newer; 2.28.1 did not run approved calls on Windows)
- A free [Salesforce Developer Edition org](https://developer.salesforce.com/signup). Use fake data only.
- A free Gemini API key from https://aistudio.google.com/apikey
- For the approval step: a Slack app connected under Settings, Workspaces, HITL Notifications in the Swytchcode app (approvals are on the Business and Enterprise plans)

## Setup

1. Clone the repo and install the requirements:

```bash
git clone https://github.com/himanihassija/renewal-desk-langgraph.git
cd renewal-desk-langgraph
pip install -r requirements.txt
```

2. Copy `.env.example` to `.env` and add your Gemini key.

3. Connect Salesforce:

```bash
swy init
swy get Salesforce
swy add method salesforce_platform_apis.data.queryAll.list
swy add method salesforce_platform_apis.data.sobjects.create2
swy add method salesforce_platform_apis.data.records.update
swy auth connect salesforce
```

Set `production_endpoint` in `.swytchcode/integrations/manifest.json` to your org's address, for example `https://your-org.develop.my.salesforce.com`.

4. Add the discount field, check the policy, and add a few fake renewal deals (examples are in `seed/`):

```bash
python create_field.py
swy policy validate
```

`swy policy validate` warns that `body.fields.Discount_Percent__c` is not a tool input. The policy still fires at run time. A 50% discount is blocked with exit code 6.

## Run

```bash
python agent.py --dry-run   # preview only, changes nothing
python agent.py             # real run
python reset.py             # put the demo deals back to their starting amounts
```

Approve the held deals in your Slack channel. An approved discount is applied by Swytchcode's background check, so it can take a couple of minutes to show up in Salesforce. Leave the window open. `swy audit policy` shows what was allowed, held and blocked.

## Notes

- **Retries cannot double-discount.** The agent sets the final amount and discount percent instead of adding to them, and skips deals that already have a discount.
- **Idempotency is not used with Salesforce.** Swytchcode's `dynamic` idempotency mode sends an `Idempotency-Key` header, which Salesforce's standard API rejects with `400 IDEMPOTENCY_NOT_SUPPORTED`. This demo keeps the mode at `none`.
- **Emails are drafts.** Customer emails are written to `out/emails` and are not sent.

## Canonical IDs Used

| Provider | Canonical ID |
|---|---|
| Salesforce | `salesforce_platform_apis.data.queryAll.list` |
| Salesforce | `salesforce_platform_apis.data.records.update` |
| Salesforce | `salesforce_platform_apis.data.sobjects.create2` |

## License

MIT. See the [LICENSE](LICENSE) file.
