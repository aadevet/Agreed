#!/usr/bin/env python3
# Load .env before anything else
import os, pathlib
_env = pathlib.Path(__file__).parent / ".env"
if _env.exists():
    for _line in _env.read_text().splitlines():
        if _line.strip() and not _line.startswith("#") and "=" in _line:
            _k, _v = _line.split("=", 1)
            os.environ.setdefault(_k.strip(), _v.strip())

"""
Adversarial Negotiation POC
Two LLM agents negotiate a software contract over 3 issues:
  - price ($)
  - delivery_weeks
  - payment_terms (net30 / net60 / net90)

Buyer prioritizes: price > payment_terms > delivery_weeks
Seller prioritizes: delivery_weeks > price > payment_terms

This creates a Pareto-improving trade: Seller gets more time, Buyer gets a lower price.
A smart agent discovers this; a dumb one just splits the difference.
"""

import json
import os
import re
from dataclasses import dataclass, field
from typing import Optional
from openai import OpenAI

# ---------------------------------------------------------------------------
# Term sheets  (private — never shown to the opposing agent)
# ---------------------------------------------------------------------------
BUYER_TERM_SHEET = {
    "role": "Buyer",
    "description": "You are purchasing a custom software platform.",
    "priorities": "Your top priority is price (lower is better). Second is payment terms (longer is better — you want net60 or net90). Delivery timeline is least important to you.",
    "limits": {
        "price":          {"walk_away": 90_000, "target": 65_000},   # walk away above $90k
        "delivery_weeks": {"walk_away": 20,     "target": 10},       # walk away above 20 weeks
        "payment_terms":  {"acceptable": ["net30", "net60", "net90"], "target": "net60"},
    },
    "opening_offer": {
        "price": 55_000,
        "delivery_weeks": 10,
        "payment_terms": "net90",
    },
}

SELLER_TERM_SHEET = {
    "role": "Seller",
    "description": "You are selling a custom software platform.",
    "priorities": "Your top priority is delivery timeline (more weeks is better — you need time to build). Second is price (higher is better). Payment terms are least important to you.",
    "limits": {
        "price":          {"walk_away": 60_000, "target": 80_000},   # walk away below $60k
        "delivery_weeks": {"walk_away": 8,      "target": 14},       # walk away below 8 weeks
        "payment_terms":  {"acceptable": ["net30", "net60", "net90"], "target": "net30"},
    },
    "opening_offer": {
        "price": 95_000,
        "delivery_weeks": 18,
        "payment_terms": "net30",
    },
}

# ---------------------------------------------------------------------------
# System prompts
# ---------------------------------------------------------------------------
def build_system_prompt(term_sheet: dict) -> str:
    role = term_sheet["role"]
    return f"""You are the {role} in a B2B software contract negotiation.

{term_sheet["description"]}

Your private information (DO NOT reveal specific numbers to the other side):
- Priorities: {term_sheet["priorities"]}
- Walk-away limits: {json.dumps(term_sheet["limits"], indent=2)}

Negotiation rules:
1. You MUST respond with valid JSON and nothing else.
2. The JSON schema is:
   {{
     "action": "propose" | "accept" | "reject",
     "terms": {{"price": <int>, "delivery_weeks": <int>, "payment_terms": "net30"|"net60"|"net90"}},
     "reasoning": "<your internal reasoning, max 2 sentences>"
   }}
3. Action meanings — use them precisely:
   - "propose": you are making or countering with a specific offer. ALWAYS include "terms".
   - "accept": you agree to the last proposal as-is. No terms needed.
   - "reject": you are walking away permanently. Only use this if the other side's terms
     are beyond your walk-away limits AND multiple rounds of negotiation have failed.
     Do NOT use "reject" just because you dislike an offer — use "propose" with a counter instead.
4. NEVER accept terms beyond your walk-away limits.
5. Be strategic: look for trades where you give on your low-priority issues to gain on your high-priority ones.
6. You have at most {MAX_ROUNDS} rounds to reach a deal.
7. A neutral mediator may occasionally step in with a bridge proposal. You should seriously consider it.
"""

MEDIATOR_SYSTEM_PROMPT = """You are a neutral mediator in a B2B software contract negotiation.
You can see every proposal both sides have made, but you do NOT know their private limits.

Your job: when talks are stalling, study the trajectory of proposals and find a creative bridge offer
that could unlock a deal. Look for dimensions where each side keeps conceding (their low priority)
vs. holding firm (their high priority) — those asymmetries are where Pareto trades hide.

You MUST respond with valid JSON and nothing else. Schema:
{
  "should_intervene": true | false,
  "suggestion": {"price": <int>, "delivery_weeks": <int>, "payment_terms": "net30"|"net60"|"net90"},
  "reasoning": "<2-3 sentences explaining the logic of your bridge offer>"
}

Only set should_intervene=true if you see a genuine opportunity. If both sides are already close,
set should_intervene=false and omit suggestion.
"""

# ---------------------------------------------------------------------------
# Agents
# ---------------------------------------------------------------------------
MAX_ROUNDS = 8
MEDIATOR_INTERVAL = 3  # mediator fires after this many rounds without a deal

def _call_openai(client: OpenAI, system: str, messages: list, max_tokens: int = 512) -> dict:
    """Shared helper: call OpenAI and parse JSON response."""
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        max_tokens=max_tokens,
        messages=[{"role": "system", "content": system}, *messages],
    )
    raw = response.choices[0].message.content
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip())
    return json.loads(raw), raw


@dataclass
class NegotiationAgent:
    role: str
    term_sheet: dict
    client: OpenAI = field(default_factory=OpenAI)
    history: list = field(default_factory=list)

    def __post_init__(self):
        self.system_prompt = build_system_prompt(self.term_sheet)

    def respond(self, incoming_message: Optional[str] = None) -> dict:
        """Generate the agent's next move."""
        messages = list(self.history)
        if incoming_message:
            messages.append({"role": "user", "content": incoming_message})

        result, raw = _call_openai(self.client, self.system_prompt, messages)

        if incoming_message:
            self.history.append({"role": "user", "content": incoming_message})
        self.history.append({"role": "assistant", "content": raw})

        return result


@dataclass
class MediatorAgent:
    client: OpenAI = field(default_factory=OpenAI)

    def intervene(self, transcript: list) -> dict:
        """
        Given the public transcript so far, decide whether to intervene
        and (if so) propose a bridge offer.
        """
        summary = "\n".join(
            f"Round {e['round']} [{e['actor']}] action={e['action']}"
            + (f" terms={e.get('terms')}" if e.get("terms") else "")
            + (f" | {e.get('reasoning', '')}" if e.get("reasoning") else "")
            for e in transcript
        )
        prompt = f"Here is the negotiation transcript so far:\n\n{summary}\n\nShould you intervene? If yes, what bridge offer do you propose?"
        result, _ = _call_openai(
            self.client,
            MEDIATOR_SYSTEM_PROMPT,
            [{"role": "user", "content": prompt}],
            max_tokens=512,
        )
        return result


# ---------------------------------------------------------------------------
# Negotiation loop
# ---------------------------------------------------------------------------
def run_negotiation() -> dict:
    client   = OpenAI()
    buyer    = NegotiationAgent("Buyer",  BUYER_TERM_SHEET,  client)
    seller   = NegotiationAgent("Seller", SELLER_TERM_SHEET, client)
    mediator = MediatorAgent(client)

    transcript = []
    last_proposal = None
    outcome = "no_deal"
    deal_terms = None

    print("\n" + "="*60)
    print("  NEGOTIATION START")
    print("="*60)

    for round_num in range(1, MAX_ROUNDS + 1):
        print(f"\n--- Round {round_num} ---")

        # --- Buyer's turn ---
        buyer_prompt = (
            "Start the negotiation with your opening offer."
            if round_num == 1
            else f"The Seller responded: {json.dumps(last_proposal)}\nYour move."
        )
        buyer_move = buyer.respond(buyer_prompt)
        seller.history.append({"role": "user", "content": f"The Buyer says: {json.dumps(buyer_move)}"})

        print(f"[BUYER]  action={buyer_move['action']}")
        if buyer_move.get("terms"):
            print(f"         terms={buyer_move['terms']}")
        print(f"         reasoning: {buyer_move.get('reasoning', '')}")
        transcript.append({"round": round_num, "actor": "Buyer", **buyer_move})

        if buyer_move["action"] == "accept" and last_proposal:
            outcome = "deal"
            deal_terms = last_proposal.get("terms") or last_proposal
            print("\n✅  BUYER ACCEPTS — DEAL REACHED")
            break
        if buyer_move["action"] == "reject" and not buyer_move.get("terms"):
            print("\n❌  BUYER WALKS AWAY — NO DEAL")
            break
        if buyer_move["action"] == "reject" and buyer_move.get("terms"):
            print("         [treated as counter-proposal]")
            buyer_move["action"] = "propose"

        last_proposal = buyer_move

        # --- Seller's turn ---
        seller_move = seller.respond(
            f"The Buyer proposes: {json.dumps(buyer_move)}\nYour move."
        )
        buyer.history.append({"role": "user", "content": f"The Seller says: {json.dumps(seller_move)}"})

        print(f"[SELLER] action={seller_move['action']}")
        if seller_move.get("terms"):
            print(f"         terms={seller_move['terms']}")
        print(f"         reasoning: {seller_move.get('reasoning', '')}")
        transcript.append({"round": round_num, "actor": "Seller", **seller_move})

        if seller_move["action"] == "accept" and last_proposal:
            outcome = "deal"
            deal_terms = buyer_move.get("terms") or buyer_move
            print("\n✅  SELLER ACCEPTS — DEAL REACHED")
            break
        if seller_move["action"] == "reject" and not seller_move.get("terms"):
            print("\n❌  SELLER WALKS AWAY — NO DEAL")
            break
        if seller_move["action"] == "reject" and seller_move.get("terms"):
            print("         [treated as counter-proposal]")
            seller_move["action"] = "propose"

        last_proposal = seller_move

        # --- Mediator's turn (every MEDIATOR_INTERVAL rounds) ---
        if round_num % MEDIATOR_INTERVAL == 0:
            print(f"\n[MEDIATOR] Reviewing transcript after round {round_num}...")
            med = mediator.intervene(transcript)
            if med.get("should_intervene") and med.get("suggestion"):
                suggestion = med["suggestion"]
                reasoning  = med.get("reasoning", "")
                print(f"[MEDIATOR] Intervening with bridge offer: {suggestion}")
                print(f"[MEDIATOR] Reasoning: {reasoning}")
                transcript.append({"round": round_num, "actor": "Mediator",
                                    "action": "suggest", "terms": suggestion,
                                    "reasoning": reasoning})

                # Present bridge offer to both sides
                bridge_msg = (
                    f"The neutral mediator has stepped in with a bridge proposal: {json.dumps(suggestion)}\n"
                    f"Mediator's reasoning: {reasoning}\n"
                    "Consider this seriously. Respond with accept, reject, or a counter-proposal."
                )
                buyer_reaction  = buyer.respond(bridge_msg)
                seller_reaction = seller.respond(bridge_msg)

                print(f"[BUYER]  reaction to bridge: action={buyer_reaction['action']} | {buyer_reaction.get('reasoning','')}")
                print(f"[SELLER] reaction to bridge: action={seller_reaction['action']} | {seller_reaction.get('reasoning','')}")
                transcript.append({"round": round_num, "actor": "Buyer",  "action": "bridge_reaction", **buyer_reaction})
                transcript.append({"round": round_num, "actor": "Seller", "action": "bridge_reaction", **seller_reaction})

                if buyer_reaction["action"] == "accept" and seller_reaction["action"] == "accept":
                    outcome = "deal"
                    deal_terms = suggestion
                    print("\n✅  BOTH SIDES ACCEPT MEDIATOR'S BRIDGE — DEAL REACHED")
                    break

                # Winning counter if one accepts and other proposes
                if buyer_reaction["action"] == "accept" and seller_reaction.get("terms"):
                    last_proposal = seller_reaction
                elif seller_reaction["action"] == "accept" and buyer_reaction.get("terms"):
                    last_proposal = buyer_reaction
            else:
                print(f"[MEDIATOR] No intervention needed yet.")

    if outcome == "no_deal" and round_num == MAX_ROUNDS:
        print("\n⏱  MAX ROUNDS REACHED — NO DEAL")

    # --- Scoring ---
    score = score_outcome(deal_terms) if deal_terms else None
    print_summary(outcome, deal_terms, score)

    return {
        "outcome": outcome,
        "deal_terms": deal_terms,
        "rounds": round_num,
        "score": score,
        "transcript": transcript,
    }


# ---------------------------------------------------------------------------
# Scoring  (compare deal to each side's target and walk-away)
# ---------------------------------------------------------------------------
def score_outcome(terms: dict) -> dict:
    if not terms:
        return {}

    price = terms.get("price", 0)
    weeks = terms.get("delivery_weeks", 0)
    pay   = terms.get("payment_terms", "net30")

    # Buyer score: lower price is better, longer payment is better
    pay_score = {"net30": 0, "net60": 50, "net90": 100}
    buyer_price_score  = max(0, 100 - (price - 55_000) / (90_000 - 55_000) * 100)
    buyer_pay_score    = pay_score.get(pay, 0)
    buyer_weeks_score  = max(0, 100 - (weeks - 8) / (20 - 8) * 100)
    buyer_total = 0.6 * buyer_price_score + 0.25 * buyer_pay_score + 0.15 * buyer_weeks_score

    # Seller score: higher price is better, more weeks is better
    seller_price_score = max(0, (price - 60_000) / (95_000 - 60_000) * 100)
    seller_pay_score   = 100 - pay_score.get(pay, 0)  # net30 is best for seller
    seller_weeks_score = max(0, (weeks - 8) / (18 - 8) * 100)
    seller_total = 0.25 * seller_price_score + 0.15 * seller_pay_score + 0.6 * seller_weeks_score

    return {
        "buyer_score":  round(buyer_total, 1),
        "seller_score": round(seller_total, 1),
        "joint_surplus": round(buyer_total + seller_total, 1),
    }


def print_summary(outcome: str, terms: Optional[dict], score: Optional[dict]):
    print("\n" + "="*60)
    print("  SUMMARY")
    print("="*60)
    print(f"Outcome: {outcome.upper()}")
    if terms:
        print(f"Deal terms:")
        print(f"  Price:          ${terms.get('price', 'N/A'):,}")
        print(f"  Delivery:       {terms.get('delivery_weeks', 'N/A')} weeks")
        print(f"  Payment terms:  {terms.get('payment_terms', 'N/A')}")
    if score:
        print(f"\nScores (0–100, higher = better for that side):")
        print(f"  Buyer:          {score['buyer_score']}")
        print(f"  Seller:         {score['seller_score']}")
        print(f"  Joint surplus:  {score['joint_surplus']} / 200")
        if score["joint_surplus"] > 130:
            print("  → Pareto-efficient deal found ✨")
        elif score["joint_surplus"] > 100:
            print("  → Reasonable deal, room for improvement")
        else:
            print("  → One side left significant value on the table")
    print("="*60 + "\n")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    result = run_negotiation()
