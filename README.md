# Renewal Desk Agent (LangGraph + Salesforce + Swytchcode)

An AI agent that works through Salesforce renewal deals and proposes a discount for each one. An LLM only proposes the discount. Swytchcode's policy layer decides what actually reaches Salesforce.

| Proposed discount | What happens |
|---|---|
| 20% or less | Applied straight away |
| 21% to 40% | Held until a manager approves in Slack, then applied |
| Above 40% | Blocked. The call never reaches Salesforce |

The agent has no discount rules in its own code. The rules live in `.swytchcode/integrations/policies.json`, so you can change a limit without touching the agent.

## How it works

A LangGraph graph with five steps:

1. **fetch_renewals**: query open renewal Opportunities from Salesforce
2. **propose_offers**: Gemini proposes a discount and writes a customer email for each deal
3. **apply_discounts**: update each Opportunity through `swy exec`, where Swytchcode checks the policy first
4. **wait_for_approvals**: for deals held for approval, wait for the manager's decision in Slack
5. **notify_and_report**: write the customer email drafts and a run report

Every Salesforce call goes through the Swytchcode CLI (`swy exec`). The agent reads the exit code to tell what happened: `0` done, `6` blocked by policy, `7` waiting for human approval.

## What you need

- Python 3.10 or newer
- The [Swytchcode CLI](https://swytchcode.com) with Salesforce connected (`swy auth connect salesforce`)
- A free [Salesforce Developer Edition org](https://developer.salesforce.com/signup). Use fake data only.
- A free Gemini API key from https://aistudio.google.com/apikey
- For the approval step: a Slack app set up under Settings, Workspaces, HITL Notifications in the Swytchcode app (approvals are on Swytchcode's Business and Enterprise plans)

## Setup

```
swy init
swy get Salesforce
swy add method salesforce_platform_apis.data.queryAll.list
swy add method salesforce_platform_apis.data.sobjects.create2
swy add method salesforce_platform_apis.data.records.update
swy auth connect salesforce
```

Set `production_endpoint` in `.swytchcode/integrations/manifest.json` to your org's address, for example `https://your-org.develop.my.salesforce.com`.

Then:

```
pip install -r requirements.txt
copy .env.example .env      (add your Gemini key)
python create_field.py      (adds a Discount Percent field to Opportunity)
swy policy validate
```

Add a few fake renewal Opportunities to your org (the `seed` folder has examples).

## Run it

```
python agent.py --dry-run   (preview only, changes nothing)
python agent.py             (real run)
python reset.py             (put the demo deals back to their starting amounts)
```

`swy audit policy` shows what the policy allowed, held and blocked.

## Things worth knowing

- **The policy reads the discount from the update itself** (`body.fields.Discount_Percent__c`). Swytchcode's checker warns that this field is not a tool input, but the policy does fire at run time. A 50% discount was blocked with exit code 6.
- **Retries cannot double-discount.** The agent sets the final amount and discount percent rather than adding to them, and it skips deals that already have a discount recorded.
- **Idempotency is not used with Salesforce.** Swytchcode's `dynamic` idempotency mode sends an `Idempotency-Key` header. Salesforce's standard API rejects it with `400 IDEMPOTENCY_NOT_SUPPORTED`, even for reads, so this demo keeps the mode at `none`.
- **Emails are drafts.** Customer emails are written to `out/emails` and not sent.
- **Approval timing.** Swytchcode checks for the manager's decision in the background, so an approved discount can take a couple of minutes to show up in Salesforce. Your computer needs to stay on.
