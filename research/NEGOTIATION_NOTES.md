# Adversarial Agentic Negotiation — Notes

## Upsides Over Human Negotiation

**No anchoring bias.** Human negotiators are cognitively anchored to the first number put on the table, even when they know it's aggressive. The SNT protocol starts from a neutral midpoint the mediator sets — neither side's opening offer poisons the space.

**No breakdown risk.** Human B2B negotiations fail 30–40% of the time due to posturing, face-saving, or miscommunication. SNT has a mathematical convergence guarantee — at most max_rounds, regardless of starting positions, and both parties know this upfront.

**No inadvertent preference revelation.** Human negotiators leak priorities through tone, reaction speed, and which counteroffers they make. SNT agents reveal only binary ordinal signals: "this dimension, please move it." Cardinal preferences stay private.

**Multi-dimensional simultaneously.** Human negotiators almost always anchor on one issue (usually price), resolve it, then move to the next. This forecloses cross-dimensional trades. SNT keeps all dimensions open throughout the entire negotiation, so a logrolling trade (I give on delivery, you give on warranty) can emerge at any point.

**Scale.** A human negotiator does 1–2 complex negotiations at a time. Agents run in parallel at zero marginal cost.

---

## Use Cases

**B2B procurement.** Large buyers (retailers, manufacturers, hospitals) negotiate with hundreds of suppliers simultaneously. The efficiency gain is enormous and the contract structure is standardized enough to extract dimensions automatically.

**Commercial real estate leases.** Rent, lease term, tenant improvement allowance, HVAC responsibility, renewal options, personal guarantee. Each side has very different priorities (landlord cares about term length and credit; tenant cares about rent and flexibility) — exactly the asymmetry SNT exploits.

**Employment offer negotiation.** High-volume and under-served: salary, equity, start date, title, remote policy, PTO. Both sides waste significant time on back-and-forth that this protocol could resolve in minutes.

**Insurance claim settlement.** Insurer and claimant negotiate settlement amount, payment structure, and release terms. Currently done by adjusters and lawyers at high cost.

**M&A term sheets.** Price, earnout structure, reps & warranties caps, indemnification baskets. Currently takes weeks of lawyer time on both sides.

**Arbitration and dispute resolution.** The most defensible product long-term — formal dispute resolution with a verifiable audit trail has regulatory legitimacy that informal negotiation tools don't.

---

## Implementation Framework

Four layers, domain-agnostic core:

**1. Ingestion layer.** Takes a contract, email thread, or term sheet and extracts negotiable dimensions, their ranges, and hard constraints. This is where an LLM adds the most value — parsing unstructured documents into the structured term sheet format the SNT engine needs.

**2. Preference elicitation layer.** Asks each party 5–10 calibration questions to set their utility weights without fully revealing walk-away numbers. Pairwise comparisons ("is price or timeline more important?") across dimension pairs give a priority ranking — enough for the mediator to do smart bisection without cardinal preference disclosure.

**3. Protocol engine.** The SNT loop with bisection. Domain-agnostic — the term sheet schema and utility function are the only domain-specific inputs. Convergence is guaranteed in at most log₂(N) rounds per dimension with bisection, or max_rounds with fixed steps.

**4. Audit and output layer.** Produces the signed deal text, a full transcript (every round's proposal and each party's response), and a post-negotiation analysis showing where the deal landed relative to each side's targets. The transcript is legally relevant — it demonstrates the negotiation was arms-length and both parties had agency at every step.
