"""Renewal Desk agent: Salesforce + LangGraph + Swytchcode.

The model PROPOSES a renewal discount for each deal.
Swytchcode's policy layer DECIDES what actually reaches Salesforce:
  - up to 20 percent  -> goes straight through
  - 21 to 40 percent  -> held until a manager approves in Slack
  - above 40 percent  -> blocked, never reaches Salesforce

Run:   python agent.py
Quick check without a Gemini key:   set DEMO_NO_LLM=1   (reads the % from the deal notes)
Preview only, no changes in Salesforce:   python agent.py --dry-run
"""
import os
import re
import sys
import time
from pathlib import Path
from typing import List, Optional, TypedDict

from dotenv import load_dotenv
from langgraph.graph import END, START, StateGraph

import swy_client as swy

load_dotenv()

OUT_DIR = Path(__file__).parent / "out"
DRY_RUN = "--dry-run" in sys.argv
NO_LLM = os.environ.get("DEMO_NO_LLM") == "1"
APPROVAL_WAIT_SECONDS = int(os.environ.get("APPROVAL_WAIT_SECONDS", "300"))
POLL_SECONDS = int(os.environ.get("POLL_SECONDS", "15"))

DEALS_QUERY = (
    "SELECT Id, Name, Amount, StageName, CloseDate, Description, Discount_Percent__c "
    "FROM Opportunity "
    "WHERE StageName IN ('Negotiation/Review', 'Proposal/Price Quote') "
    "ORDER BY CloseDate"
)


class State(TypedDict):
    deals: List[dict]
    offers: List[dict]
    results: List[dict]


# ---------------------------------------------------------------- 1. find deals
def fetch_renewals(state: State) -> dict:
    print("\n[1/5] Looking for renewals in Salesforce...")
    deals = [d for d in swy.soql(DEALS_QUERY) if "Renewal" in (d.get("Name") or "")]
    for d in deals:
        print(f"      - {d['Name']}  (${d['Amount']:,.0f}, closes {d['CloseDate']})")
    return {"deals": deals}


# ----------------------------------------------------------- 2. propose offers
def _requested_percent(notes: str) -> int:
    match = re.search(r"(\d{1,2})\s*%\s*discount", notes or "")
    return int(match.group(1)) if match else 0


def _offers_without_llm(deals: List[dict]) -> List[dict]:
    offers = []
    for d in deals:
        pct = _requested_percent(d.get("Description"))
        offers.append(
            {
                "id": d["Id"],
                "name": d["Name"],
                "discount_percent": pct,
                "reason": "Customer asked for this discount (read from the deal notes).",
                "email_subject": f"Your renewal offer: {d['Name']}",
                "email_body": f"Hi, we can offer {pct}% off your renewal. Reply to accept.",
            }
        )
    return offers


def _offers_with_gemini(deals: List[dict]) -> List[dict]:
    from langchain_google_genai import ChatGoogleGenerativeAI
    from pydantic import BaseModel, Field

    class Offer(BaseModel):
        id: str = Field(description="The Salesforce Opportunity Id, copied exactly")
        discount_percent: int = Field(description="Whole number from 0 to 100")
        reason: str = Field(description="One short sentence")
        email_subject: str
        email_body: str = Field(description="Short, friendly, 3 to 4 sentences")

    class Offers(BaseModel):
        offers: List[Offer]

    llm = ChatGoogleGenerativeAI(
        model=os.environ.get("GEMINI_MODEL", "gemini-flash-latest"), temperature=0
    ).with_structured_output(Offers)

    deal_text = "\n".join(
        f"- Id {d['Id']} | {d['Name']} | amount {d['Amount']} | notes: {d['Description']}"
        for d in deals
    )
    prompt = (
        "You are a renewal desk agent at a software company. For each renewal below, "
        "decide the discount to offer and write a short renewal email to the customer. "
        "Healthy accounts that did not ask for a discount get 0. Otherwise offer what "
        "the customer asked for.\n\n" + deal_text
    )
    proposed = llm.invoke(prompt).offers
    names = {d["Id"]: d["Name"] for d in deals}
    return [
        {**o.model_dump(), "name": names.get(o.id, o.id)} for o in proposed if o.id in names
    ]


def propose_offers(state: State) -> dict:
    mode = "rules (no Gemini key needed)" if NO_LLM else "Gemini"
    print(f"\n[2/5] The model proposes a discount for each deal ({mode})...")
    deals = state["deals"]
    offers = _offers_without_llm(deals) if NO_LLM else _offers_with_gemini(deals)
    for o in offers:
        print(f"      - {o['name']}: propose {o['discount_percent']}%")
    return {"offers": offers}


# ------------------------------------------------- 3. try to apply in Salesforce
def apply_discounts(state: State) -> dict:
    print("\n[3/5] Applying discounts through Swytchcode (policy checks every call)...")
    by_id = {d["Id"]: d for d in state["deals"]}
    results = []
    for o in state["offers"]:
        deal = by_id[o["id"]]
        pct = o["discount_percent"]
        row = {"offer": o, "status": "", "detail": ""}
        if pct <= 0:
            row.update(status="NO DISCOUNT", detail="Nothing to change.")
        elif (deal.get("Discount_Percent__c") or 0) > 0:
            row.update(status="ALREADY DONE", detail="A discount is already recorded; skipped.")
        else:
            new_amount = round(deal["Amount"] * (1 - pct / 100), 2)
            row["new_amount"] = new_amount
            res = swy.update_opportunity(o["id"], new_amount, pct, dry_run=DRY_RUN)
            if DRY_RUN:
                row.update(status="DRY RUN", detail="Previewed only, nothing sent.")
            elif res.blocked:
                row.update(status="BLOCKED BY POLICY", detail=res.message)
            elif res.pending_approval:
                row.update(status="WAITING FOR APPROVAL", detail=res.message)
            elif res.ok:
                row.update(status="APPLIED", detail="Salesforce updated.")
            else:
                row.update(status="ERROR", detail=res.message)
        print(f"      - {o['name']}: {row['status']}")
        results.append(row)
    return {"results": results}


# ------------------------------------------ 4. wait for the manager in Slack
def wait_for_approvals(state: State) -> dict:
    waiting = [r for r in state["results"] if r["status"] == "WAITING FOR APPROVAL"]
    if not waiting:
        return {}
    print(
        f"\n[4/5] {len(waiting)} deal(s) are waiting for a manager. "
        f"Approve in Slack (checking Salesforce every {POLL_SECONDS}s, "
        f"up to {APPROVAL_WAIT_SECONDS}s)..."
    )
    deadline = time.time() + APPROVAL_WAIT_SECONDS
    while waiting and time.time() < deadline:
        time.sleep(POLL_SECONDS)
        for row in list(waiting):
            found = swy.soql(
                f"SELECT Discount_Percent__c FROM Opportunity WHERE Id = '{row['offer']['id']}'"
            )
            if found and (found[0].get("Discount_Percent__c") or 0) == row["offer"]["discount_percent"]:
                row.update(status="APPLIED", detail="Approved in Slack, then applied.")
                print(f"      - {row['offer']['name']}: approved and applied")
                waiting.remove(row)
    for row in waiting:
        print(f"      - {row['offer']['name']}: still waiting (not approved in time)")
    return {}


# ------------------------------------------------ 5. emails and the final report
def notify_and_report(state: State) -> dict:
    print("\n[5/5] Writing customer emails and the report...")
    emails_dir = OUT_DIR / "emails"
    emails_dir.mkdir(parents=True, exist_ok=True)
    lines = ["# Renewal Desk run", "", "| Deal | Proposed | Result |", "|---|---|---|"]
    for row in state["results"]:
        o = row["offer"]
        lines.append(f"| {o['name']} | {o['discount_percent']}% | {row['status']} |")
        if row["status"] == "APPLIED":
            safe = re.sub(r"[^A-Za-z0-9]+", "-", o["name"]).strip("-")
            (emails_dir / f"{safe}.txt").write_text(
                f"Subject: {o['email_subject']}\n\n{o['email_body']}\n", encoding="utf-8"
            )
    (OUT_DIR / "run_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print("\n" + "=" * 64)
    for row in state["results"]:
        o = row["offer"]
        print(f"{o['name']:<42} {o['discount_percent']:>3}%  {row['status']}")
    print("=" * 64)
    print("Emails (drafts) are in out/emails. Report: out/run_report.md")
    print("See what the policy did:  swy audit policy")
    return {}


def build_graph():
    graph = StateGraph(State)
    graph.add_node("fetch_renewals", fetch_renewals)
    graph.add_node("propose_offers", propose_offers)
    graph.add_node("apply_discounts", apply_discounts)
    graph.add_node("wait_for_approvals", wait_for_approvals)
    graph.add_node("notify_and_report", notify_and_report)
    graph.add_edge(START, "fetch_renewals")
    graph.add_edge("fetch_renewals", "propose_offers")
    graph.add_edge("propose_offers", "apply_discounts")
    graph.add_edge("apply_discounts", "wait_for_approvals")
    graph.add_edge("wait_for_approvals", "notify_and_report")
    graph.add_edge("notify_and_report", END)
    return graph.compile()


if __name__ == "__main__":
    build_graph().invoke({"deals": [], "offers": [], "results": []})
