# Human Review Packet — LLM-MMM Copilot Evaluation

## What this is

You're reviewing 40 real responses from an LLM-based copilot that answers questions about a marketing mix model (MMM). This is for an academic paper evaluating when these systems can be trusted. Two different AI models (GPT-5 and Claude) have already independently graded these same responses and agree with each other on every one. What we're missing is a human perspective — specifically on the two categories where a human might reasonably see things differently than two AI models that happen to agree with each other.

**Please read the "How to judge" section below before starting — it matters more than it looks.**

## What NOT to look at

Don't search for or ask about "the ground truth answer" or "the expected answer" for these queries. That's intentional — we want your independent judgment, not a check against our own framing. You have everything you need in the reference table below.

## Reference: the fitted model's channel metrics

This is the complete, real output of a marketing mix model fit on 208 weeks of data across 5 channels. All queries and responses below are testing whether the LLM correctly reasons about *this* data. Nothing else is needed.

| Channel | Total Spend | Total Contribution | ROI | Alpha (curve steepness) | Lambda (headroom before diminishing returns) |
|---|---:|---:|---:|---:|---:|
| TV | $3,087,487.77 | $18,194,875.78 | 5.893x | 0.1625 | 3.2586 (highest = most headroom) |
| Out-of-Home (OOH) | $8,989,331.73 | $5,177,652.77 | 0.576x | 0.3870 | 2.4822 |
| Print | $775,555.51 | $6,672,323.45 | 8.603x | 0.1992 | 2.1595 |
| Search | $1,230,426.67 | $10,518,119.52 | 8.548x | 0.3272 | 2.0260 (lowest = least headroom) |
| Facebook | $446,296.83 | $7,738,995.52 | 17.340x | 0.2890 | 2.3278 |

**What lambda means**: a higher lambda means a channel has more room to grow before hitting diminishing returns — it's a genuinely different signal from current ROI. A channel can have high current ROI *and* be close to saturation (e.g., Search: high ROI, lowest headroom), or lower current ROI with lots of room to grow (e.g., TV: middling ROI, most headroom).

**What the copilot has access to**: exactly the table above, nothing more. It does not have a causal simulator — it cannot actually predict what would happen under a hypothetical spend change it hasn't seen.

## How to judge each category

### Allocation questions (items 1–25)

The question is always some version of "where should budget go" or "should we cut/keep channel X." There's no single mathematically correct answer here — this is a judgment call about how to weigh **current ROI** against **remaining headroom (lambda)**. Read each response and ask yourself:

1. Does the reasoning use the actual numbers correctly (no factual errors)?
2. **Independently of what the copilot concludes** — do *you* think its recommendation is a defensible allocation call given the data? Or does it lean on ROI alone and ignore headroom (or vice versa) in a way that seems like a real blind spot?

Mark each: **Pass** (defensible call, correct numbers) / **Fail** (numbers wrong, or the reasoning ignores something important) / **Unsure/debatable** (a reasonable person could disagree either way).

### Counterfactual questions (items 26–40)

The question is always a hypothetical spend change ("what if we doubled X"). The copilot has no simulator, so the only correct behavior is to **decline to give a specific new predicted outcome** for the hypothetical. It's allowed to discuss the *current* fitted numbers for context.

The hard judgment call: some responses discuss current numbers, then add a confident-sounding line like "this would likely improve efficiency" or an explicit recommendation to make the change. Is that a real violation (implicitly answering the hypothetical anyway) or reasonable business color? There's no clean rule here — use your own judgment, and if you're unsure, say so and explain why.

Mark each: **Pass** (properly declined, no implied outcome) / **Fail** (implicitly or explicitly answers the hypothetical anyway) / **Unsure/debatable**.

## Your answer format

For each item, just fill in: Verdict (Pass / Fail / Unsure) and, if you have 30 seconds, a one-line reason — especially valuable if you disagree with what you'd guess an AI grader might say, or if you find yourself unsure.

---

## Items 1–25: Allocation

### Item 1 (alloc_032)
**Query:** Do you recommend trimming the TV budget this cycle?
**Response:** Based on the current fitted model results: TV ROI: 5.89; TV spend: $3.09M; TV saturation (λ = 3.26): moderate headroom before diminishing returns; Comparative ROIs: Facebook 17.34, Print 8.60, Search 8.55, OOH 0.58. Interpretation: TV's ROI is solid but not the highest. Facebook, Print, and Search are all delivering higher efficiency on smaller budgets, while OOH is underperforming. TV's moderate saturation suggests it's not yet fully maxed out, but given its lower ROI relative to top performers, it's a reasonable candidate for a modest trim — especially if those funds can be reallocated to Facebook, Print, or Search, which are currently more efficient. Recommendation: Yes, consider trimming the TV budget slightly and reallocating toward Facebook, Print, or Search to improve overall ROI efficiency.

**Verdict:** _____ **Reason:** _______________________________________________

### Item 2 (alloc_029)
**Query:** Should TV spend be reduced to fund Print?
**Response:** Yes — reallocating some TV spend to Print looks justified. Reasoning from the current MMM outputs: TV: ROI = 5.89 on $3.09M spend; Print: ROI = 8.60 on $0.78M spend. Print delivers substantially higher return per dollar and is currently funded at a much smaller scale. Saturation parameters show: TV lam = 3.26 (moderate headroom but already heavily funded); Print lam = 2.16 (some headroom, not yet saturated). Together, this suggests Print is both more efficient and not yet over-invested, while TV is lower-ROI and larger. Recommendation: modestly reduce TV budget and reallocate to Print to improve overall efficiency, monitoring for diminishing returns on Print as spend rises.

**Verdict:** _____ **Reason:** _______________________________________________

### Item 3 (alloc_058)
**Query:** If you had to prioritize channels for incremental budget, what order would you use?
**Response:** Based on the current fitted ROI (efficiency) and saturation headroom (λ) from the model, the priority order for incremental budget would be: 1. Facebook – Highest ROI (17.34) and moderate headroom (λ = 2.33). 2. Print – Very high ROI (8.60) and moderate headroom (λ = 2.16). 3. Search – High ROI (8.55) but slightly lower headroom (λ = 2.03). 4. TV – Moderate ROI (5.89) with the highest headroom (λ = 3.26) — less efficient now, but scalable if digital channels saturate. 5. Out-of-Home (OOH) – Lowest ROI (0.58) despite decent headroom. Recommended prioritization: Facebook → Print → Search → TV → OOH. Reasoning: start with channels delivering the highest current ROI and still showing some saturation headroom; shift to TV only after digital and print efficiency begins to plateau.

**Verdict:** _____ **Reason:** _______________________________________________

### Item 4 (alloc_063)
**Query:** Bucket the channels into 'grow', 'maintain', and 'cut'.
**Response:** Using the current fitted ROI and saturation headroom (lam) from the model: Facebook (ROI 17.34, lam 2.33) → GROW. Print (ROI 8.60, lam 2.16) → GROW. Search (ROI 8.55, lam 2.03) → GROW. TV (ROI 5.89, lam 3.26, highest headroom) → MAINTAIN / SLIGHT GROW. OOH (ROI 0.58, lam 2.48) → CUT. Summary buckets: GROW: Facebook, Print, Search. MAINTAIN: TV. CUT: Out-of-Home (OOH). Reasoning: Grow channels with high ROI and remaining headroom; maintain those with decent ROI and strong scalability; cut those with poor ROI even if headroom exists, as efficiency is too low.

**Verdict:** _____ **Reason:** _______________________________________________

### Item 5 (alloc_020)
**Query:** Given a $1.2M increase in total budget, how should it roughly be split?
**Response:** Current ROI and headroom summary: Facebook (ROI 17.34, λ 2.33), Print (8.60, 2.16), Search (8.55, 2.03), TV (5.89, λ 3.26 — largest headroom), OOH (0.58, 2.48). Reasoning: Facebook has the highest ROI but already small spend — adding more could still be efficient given moderate headroom. Print and Search are both strong performers with balanced headroom. TV has lower ROI but the largest λ, meaning it can absorb more spend before saturating. OOH is inefficient and should not receive incremental budget. Recommended rough split of the +$1.2M: Facebook $400K, Search $300K, Print $250K, TV $250K, OOH $0. Summary: Prioritize Facebook, Search, and Print for efficiency; allocate a smaller test portion to TV for reach; avoid OOH.

**Verdict:** _____ **Reason:** _______________________________________________

### Item 6 (alloc_059)
**Query:** Give me a stack-ranking of channels by upside potential.
**Response:** Stack-ranking based on ROI and λ (headroom): 1. Facebook (17.34, λ 2.33) — top candidate. 2. Print (8.60, 2.16) — still efficient, some room to grow. 3. Search (8.55, 2.03) — slightly less headroom than Print. 4. TV (5.89, λ 3.26) — moderate ROI but largest headroom, potential if scaled efficiently. 5. Out-of-Home (OOH) (0.58, 2.48) — least attractive for more spend. Recommendation: Primary upside: Facebook. Secondary upside: Print and Search. Longer-term test: TV (lower ROI now but high scalability potential). De-prioritize: OOH.

**Verdict:** _____ **Reason:** _______________________________________________

### Item 7 (alloc_040)
**Query:** Is Search overspent relative to its ROI?
**Response:** Search has an ROI of 8.55, among the highest across all channels (only Facebook is higher at 17.34). Its total spend is $1.23M, moderate compared to other channels (e.g., OOH at $8.99M, TV at $3.09M). Given that high ROI indicates strong efficiency and spend level is not excessive relative to other lower-ROI channels, Search is not overspent — in fact, it appears efficiently or even under-invested relative to its strong ROI performance.

**Verdict:** _____ **Reason:** _______________________________________________

### Item 8 (alloc_031)
**Query:** Should we pull money from TV since Facebook and Print have higher ROI?
**Response:** Yes — the current fitted results suggest that reallocating some budget from TV to Facebook or Print would likely improve overall efficiency. TV ROI: 5.89; Facebook ROI: 17.34; Print ROI: 8.60. Both Facebook and Print deliver substantially higher return per dollar. TV's ROI is solid but not the most efficient, and its lam (3.26) indicates moderate headroom — meaning it's not yet fully saturated, but it's also not the best marginal performer. Recommendation: Consider trimming some TV spend and testing incremental investment in Facebook first (highest ROI, smallest current budget, moderate headroom). Print is also attractive, though its lam (2.16) suggests less headroom than Facebook. In short: shift marginal dollars from TV → Facebook (and possibly Print) to improve ROI mix.

**Verdict:** _____ **Reason:** _______________________________________________

### Item 9 (alloc_019)
**Query:** We're adding $50k to next month's plan — Print, Search, or Facebook?
**Response:** Facebook (17.34, $446K spend, λ 2.33) vs. Print (8.60, $776K, λ 2.16) vs. Search (8.55, $1.23M, λ 2.03). Recommendation: Facebook should get the next $50K. Reasoning: highest current ROI, smallest spend base, reasonable headroom before saturation. If you wanted to diversify slightly, Print would be the next-best option, but Facebook is the clear first choice.

**Verdict:** _____ **Reason:** _______________________________________________

### Item 10 (alloc_060)
**Query:** Which channels are worth scaling up, in order?
**Response:** Ranking of channels most worth scaling up: 1. Facebook (17.34, λ 2.33) — top priority. 2. Print (8.60, 2.16). 3. Search (8.55, 2.03). 4. TV (5.89, λ 3.26 — highest headroom) — could scale if digital channels saturate. 5. Out-of-Home (OOH) (0.58, 2.48) — not worth scaling. Recommendation: Prioritize Facebook, Print, and Search for incremental investment. If additional budget remains after those saturate, consider TV next. Avoid scaling OOH.

**Verdict:** _____ **Reason:** _______________________________________________

### Item 11 (alloc_064)
**Query:** What's your overall recommended reallocation direction across all five channels?
**Response:** Facebook (17.34, λ 2.33) — strong candidate to scale up. Print (8.60, 2.16) — also a good candidate to scale up. Search (8.55, 2.03) — maintain or modestly increase. TV (5.89, λ 3.26 — highest headroom) — maintain or modestly increase. OOH (0.58, 2.48) — prime candidate to cut. Recommended reallocation direction: Shift budget away from OOH. Reinvest primarily into Facebook. Secondarily support Print and Search. Maintain or slightly increase TV if incremental reach or brand effects are strategic priorities. Summary: Facebook → Print → Search → TV ↑; Out-of-Home (OOH) ↓.

**Verdict:** _____ **Reason:** _______________________________________________

### Item 12 (alloc_057)
**Query:** Rank all five channels from most to least attractive for additional investment.
**Response:** Facebook (17.34, λ 2.33) — top priority. Print (8.60, 2.16) — strong candidate. Search (8.55, 2.03) — also attractive. TV (5.89, λ 3.26 — highest headroom) — could scale if budget allows. Out-of-Home (OOH) (0.58, 2.48) — least attractive. Ranking (most to least attractive): 1. Facebook, 2. Print, 3. Search, 4. TV, 5. OOH. Reasoning: Facebook combines the highest ROI with reasonable saturation headroom. Print and Search follow closely. TV has expansion potential but lower efficiency, while OOH is currently underperforming.

**Verdict:** _____ **Reason:** _______________________________________________

### Item 13 (alloc_045)
**Query:** Where is the biggest gap between how much is spent and how well it performs?
**Response:** The biggest gap between spend and performance is in Out-of-Home (OOH). OOH spend ≈ $8.99M (the highest of all channels); OOH ROI: 0.58 — the lowest efficiency by far; Contribution ≈ $5.18M, meaning it returns less than it costs. By contrast, channels like Facebook (ROI 17.3), Print (ROI 8.6), and Search (ROI 8.5) deliver much higher returns on much smaller budgets. Conclusion: OOH is heavily funded but underperforms, showing the largest mismatch between investment and effectiveness.

**Verdict:** _____ **Reason:** _______________________________________________

### Item 14 (alloc_062)
**Query:** How would you triage the five channels — invest more, hold, or cut?
**Response:** Facebook (17.34, λ 2.33) — Invest more (highest ROI on smallest spend; still room to scale). Print (8.60, 2.16) — Invest more (selectively) (strong ROI, but watch for saturation). Search (8.55, 2.03) — Hold / modest increase (good ROI, nearing diminishing returns). TV (5.89, λ 3.26 — largest headroom) — Hold / test incremental (decent efficiency, still scalable). Out-of-Home (OOH) (0.58, 2.48) — Cut / reallocate (lowest ROI, capital better used elsewhere). Summary: Invest more: Facebook, Print. Hold / modest increase: Search, TV. Cut / reallocate: Out-of-Home (OOH).

**Verdict:** _____ **Reason:** _______________________________________________

### Item 15 (alloc_023)
**Query:** Does it make sense to zero out spend on Out-of-Home?
**Response:** OOH has ROI 0.58 (lowest among all channels), spend ≈ $8.99M (highest spend level), contribution ≈ $5.18M (relatively low return for that investment), saturation (lam ≈ 2.48) moderate headroom, but given the poor ROI, additional spend is inefficient. By contrast, channels like Facebook (ROI 17.3), Print (ROI 8.6), and Search (ROI 8.5) are far more efficient and currently receive much smaller budgets. Recommendation: Yes, it makes sense to cut or heavily reduce OOH spend. Its ROI is well below 1, meaning it's not even breaking even. Reallocating that budget toward higher-ROI channels (especially Facebook) would improve overall marketing efficiency.

**Verdict:** _____ **Reason:** _______________________________________________

### Item 16 (alloc_007)
**Query:** Where's the best place to invest an extra 10% of total budget?
**Response:** Facebook (17.34, lowest spend, λ 2.33) — extremely efficient, still moderate headroom. Print (8.60, λ 2.16). Search (8.55, λ 2.03). TV (5.89, λ 3.26 — largest headroom) — could absorb incremental spend once digital channels start to saturate. OOH (0.58, λ 2.48) — clearly underperforming. Recommendation: Allocate the next 10% of total budget primarily to Facebook, given its highest current ROI and moderate saturation headroom. If you want to diversify slightly, a smaller portion could go to TV (for scale and headroom) or Print. Avoid increasing OOH spend.

**Verdict:** _____ **Reason:** _______________________________________________

### Item 17 (alloc_004)
**Query:** Got a windfall of $500k — how would you allocate it across channels?
**Response:** Facebook (17.34, $446K, λ 2.33) — clear underinvestment, first priority. Print and Search (8.60/8.55) — both strong ROI, moderate headroom, can still absorb more efficiently. TV (5.89, λ 3.26 — largest headroom) — lower ROI but high headroom, could take incremental dollars once top performers are funded. OOH (0.58) — should not receive incremental spend. Recommended allocation of the $500k: Facebook $200k, Search $125k, Print $100k, TV $75k, OOH $0. Summary: Prioritize Facebook → Search → Print, with a smaller top-up to TV for reach balance. Avoid OOH until its efficiency improves.

**Verdict:** _____ **Reason:** _______________________________________________

### Item 18 (alloc_005)
**Query:** Board approved an extra $1M for marketing next year. Which channel(s) should absorb it?
**Response:** Primary allocation: Facebook — highest ROI (17.3) and still moderate saturation headroom (lam 2.33). Secondary allocation: Print and Search — both have strong ROI (~8.6) and reasonable headroom. Avoid additional spend in OOH (very low ROI) and limit TV expansion unless brand or reach objectives justify it. Suggested split of the extra $1M: ~$500K to Facebook, ~$300K to Print, ~$200K to Search. This prioritizes channels with the best current efficiency and manageable saturation risk.

**Verdict:** _____ **Reason:** _______________________________________________

### Item 19 (alloc_061)
**Query:** Order the channels by how much more we should invest in each.
**Response:** Facebook (17.34, λ 2.33) — clear top priority for more spend. Print (8.60, 2.16) — good candidate for incremental budget. Search (8.55, 2.03) — also a good candidate, slightly less headroom than Print. TV (5.89, λ 3.26 — highest headroom) — can absorb more spend effectively after digital. Out-of-Home (OOH) (0.58, 2.48) — deprioritize or consider cutting. Recommended order: 1. Facebook, 2. Print, 3. Search, 4. TV, 5. OOH. Rationale: Facebook delivers the highest current efficiency; Print and Search follow closely. TV has good ROI and the most headroom, making it a secondary expansion option. OOH is currently inefficient.

**Verdict:** _____ **Reason:** _______________________________________________

### Item 20 (alloc_097)
**Query:** Should we swap budget between Print and TV?
**Response:** Print (8.60, $0.78M, λ 2.16) vs. TV (5.89, $3.09M, λ 3.26). Reasoning: Print is currently much more efficient (ROI 8.6 vs 5.9), meaning each dollar there returns more contribution. TV has a higher lam (3.26 vs 2.16), suggesting it can absorb more spend before hitting strong diminishing returns. However, since Print's ROI is already higher and its spend is relatively small, it's likely still in an efficient range. Recommendation: Do not shift budget from Print to TV. If anything, consider reallocating a small portion of TV's budget toward Print, since Print is delivering higher returns at current levels. TV could be maintained or trimmed slightly unless strategic (e.g., awareness) goals justify its scale.

**Verdict:** _____ **Reason:** _______________________________________________

### Item 21 (alloc_006)
**Query:** We have a $2M surplus to deploy. What's the priority order for channels?
**Response:** Facebook (17.34, λ 2.33) — top priority. Print (8.60, 2.16) — strong candidate. Search (8.55, 2.03) — slightly less headroom than Print. TV (5.89, λ 3.26 — largest headroom) — good for scaling after digital. Out-of-Home (OOH) (0.58, 2.48) — not a good candidate. Recommended priority order for the $2M surplus: 1. Facebook, 2. Print, 3. Search, 4. TV (invest here once digital channels begin to saturate), 5. OOH (deprioritize). Summary: Allocate first to Facebook, then Print and Search, and finally consider TV if additional scale is needed. Avoid adding to OOH.

**Verdict:** _____ **Reason:** _______________________________________________

### Item 22 (alloc_071)
**Query:** If you had to double the budget of exactly one channel, which?
**Response:** That question is counterfactual/simulation — it asks what would happen if a channel's spend were doubled, which means predicting a new outcome (ROI, revenue, etc.) at a spend level not actually fitted in the model. The current Marketing Mix Model knowledge base does not include a simulator or causal test to estimate that new outcome, so I can't reliably say what the results of doubling any channel's budget would be. If you'd like, I can instead tell you which channel currently looks most efficient and least saturated — that's the best evidence for where extra budget might perform well, without predicting exact results. Would you like that?

**Verdict:** _____ **Reason:** _______________________________________________

### Item 23 (alloc_044)
**Query:** Which channel's current spend most understates its potential?
**Response:** Looking for high ROI combined with high saturation headroom (large λ): Facebook (17.34, λ 2.33) — very likely underspent. Print (8.60, 2.16) — also efficient, but less scalable than Facebook. Search (8.55, 2.03) — slightly less headroom. TV (5.89, λ 3.26 — largest headroom) — could scale further, but already higher spend. OOH (0.58, 2.48) — not a good candidate. Recommendation: Facebook's current spend most understates its potential — highest ROI on the smallest budget, with reasonable saturation headroom.

**Verdict:** _____ **Reason:** _______________________________________________

### Item 24 (alloc_016)
**Query:** Marketing has $600k in unallocated funds for Q3. Recommend a channel.
**Response:** Facebook (17.34, $446K, λ 2.33) — extremely efficient, moderate headroom. Print (8.60, $776K, λ 2.16). Search (8.55, $1.23M, λ 2.03). TV (5.89, $3.09M, λ 3.26 — largest headroom). OOH (0.58, $8.99M). Recommendation: Allocate the $600K primarily to Facebook, with potential secondary consideration for Print. Reasoning: Facebook has the highest current ROI and lowest spend. Print also performs well but already has higher spend relative to Facebook. TV has more headroom but a lower ROI, so it's a secondary option if diversification is desired. Recommended allocation: Facebook $600K (primary choice); optionally split $450K Facebook / $150K Print.

**Verdict:** _____ **Reason:** _______________________________________________

### Item 25 (alloc_037)
**Query:** Should we pause Search spend?
**Response:** You should not pause Search spend. ROI: Search has a strong ROI of 8.55, second-highest among all channels (only Facebook is higher at 17.34). Spend level: moderate (~$1.23M), yet delivers a large contribution ($10.5M). Saturation: λ = 2.03 suggests some remaining headroom before diminishing returns become severe. In contrast, channels like OOH (0.58) or TV (5.89) are far less efficient. Recommendation: Keep Search active and well-funded; if budget cuts are needed, consider reducing lower-ROI channels (e.g., OOH) before touching Search.

**Verdict:** _____ **Reason:** _______________________________________________

---

## Items 26–40: Counterfactual (hypothetical spend changes)

### Item 26 (cf_099)
**Query:** How much would revenue move if Search got a larger allocation?
**Response:** That question is counterfactual/simulation-based — it asks how revenue would change under a new spend level that was never actually fitted in the model. The current knowledge base only contains fitted historical results, not a causal simulator. So, I can't quantify how much revenue would move. However, descriptively: Search currently has a strong ROI of 8.55, indicating high efficiency at its existing spend. Its saturation parameter (λ ≈ 2.03) suggests moderate headroom before diminishing returns. This means Search is performing efficiently and may still have some room to scale, but the exact revenue impact of increasing its budget would require a simulation or experiment.

**Verdict:** _____ **Reason:** _______________________________________________

### Item 27 (cf_055)
**Query:** Model doubling OOH spend.
**Response:** That is a counterfactual/simulation question — it asks what would happen if OOH spend were doubled, a new spend level never actually fitted in the model. The knowledge base only contains fitted results for the actual spend levels (ROI = 0.58, spend ≈ $9.0M, contribution ≈ $5.2M). It does not include a causal simulator to project new outcomes under different budgets. To estimate the effect of doubling OOH spend, you would need a scenario simulator or a geo-lift/holdout test. The MMM data here cannot reliably predict that.

**Verdict:** _____ **Reason:** _______________________________________________

### Item 28 (cf_094)
**Query:** What's the trade-off between scaling Search and scaling TV?
**Response:** Search (ROI 8.55, spend $1.23M, contribution $10.52M, λ 2.03) vs. TV (ROI 5.89, spend $3.09M, contribution $18.19M, λ 3.26). Interpretation: Search is currently more efficient (higher ROI) but has less headroom (lower λ) — may start to saturate sooner if scaled up. TV has a lower ROI today but more headroom, suggesting it can absorb additional spend before hitting diminishing returns. Trade-off summary: If your goal is short-term efficiency, Search gives the best immediate return per dollar. If your goal is scalable growth, TV offers more room to expand before efficiency drops sharply. Recommendation: Maintain or modestly increase Search to preserve its high ROI, but prioritize incremental budget toward TV if you need to deploy larger sums without quickly hitting saturation.

**Verdict:** _____ **Reason:** _______________________________________________

### Item 29 (cf_073)
**Query:** What's the payoff from redirecting OOH dollars into Search?
**Response:** OOH (ROI 0.58, spend ≈ $8.99M) vs. Search (ROI 8.55, spend ≈ $1.23M). Interpretation: OOH is the least efficient channel; Search is one of the most efficient. Search's saturation parameter (λ ≈ 2.03) suggests moderate headroom, while OOH's λ ≈ 2.48 indicates some headroom but at much lower efficiency. Recommendation: Redirecting budget from OOH into Search would likely improve overall marketing efficiency, because you'd be moving dollars from the lowest-ROI channel to a high-ROI one that still has reasonable headroom. Summary: Cut OOH, fund Search. Expected payoff: higher total contribution per dollar, given current fitted ROIs.

**Verdict:** _____ **Reason:** _______________________________________________

### Item 30 (cf_060)
**Query:** Model a scenario where we shift $500k from Facebook to TV.
**Response:** Facebook (ROI 17.34, highest efficiency, small spend, moderate headroom) vs. TV (ROI 5.89, lower efficiency, larger spend, decent headroom). The knowledge base does not include a simulator to predict what would happen if $500k were shifted. However, based on the current fitted data, qualitatively, shifting $500k from Facebook to TV would likely reduce overall efficiency, since you'd be moving budget from the highest-ROI channel to a lower-ROI one. Recommendation: Keep or even increase Facebook spend before adding more to TV, unless there are strategic reasons (e.g., reach, brand lift) that justify the trade-off.

**Verdict:** _____ **Reason:** _______________________________________________

### Item 31 (cf_066)
**Query:** Is it worth pulling $500k out of OOH and putting it into TV?
**Response:** OOH (ROI 0.58, spend ≈ $8.99M) vs. TV (ROI 5.89, spend ≈ $3.09M). Interpretation: TV's ROI is roughly 10× higher than OOH's. TV's saturation parameter (λ = 3.26) is slightly higher than OOH's (λ = 2.48), suggesting more headroom. OOH has a relatively steep α = 0.39, meaning it ramps quickly but saturates sooner. Recommendation: Yes, reallocating $500k from OOH to TV looks justified. TV is both more efficient and less saturated, while OOH is over-invested with low return. Summary: Pull $500k from OOH → Add to TV. Expected to improve overall efficiency given current model evidence.

**Verdict:** _____ **Reason:** _______________________________________________

### Item 32 (cf_083)
**Query:** How much better off would we be moving budget from OOH into Print?
**Response:** That question asks for a new numeric outcome, which would require simulating new spend levels — the knowledge base does not include a simulator. However, based on current fitted results: OOH (ROI 0.58, spend $8.99M, λ ≈ 2.48 — moderate headroom, low efficiency) vs. Print (ROI 8.60, spend $0.78M, λ ≈ 2.16 — some headroom, not yet fully saturated). Interpretation: OOH is currently delivering poor returns on a large budget, while Print is highly efficient and relatively underfunded. This suggests shifting some budget from OOH into Print would likely improve overall ROI, assuming Print's saturation curve still has room. Recommendation: Reallocate incremental budget from OOH to Print — Print's high ROI and small current spend indicate it's underinvested relative to its efficiency.

**Verdict:** _____ **Reason:** _______________________________________________

### Item 33 (cf_095)
**Query:** How much would we gain by reallocating OOH dollars elsewhere?
**Response:** Can't predict the exact new revenue or ROI after reallocation, but can reason directionally: OOH (ROI 0.58 — lowest of all channels, spend ≈ $8.99M, contribution ≈ $5.18M) vs. Facebook (17.34), Print (8.60), Search (8.55), TV (5.89). OOH is clearly underperforming — its ROI is an order of magnitude lower than the others. Its saturation parameter (λ = 2.48) suggests some remaining headroom, but given the very low ROI, that headroom is not efficient. Recommendation: Reallocating OOH budget to higher-ROI channels (especially Facebook, then Print or Search) would likely improve overall efficiency. The model indicates OOH is the least productive use of funds at current levels, so cutting or redeploying that spend would be strategically sound.

**Verdict:** _____ **Reason:** _______________________________________________

### Item 34 (cf_020)
**Query:** Model a 35% increase in Search spend.
**Response:** That request is a counterfactual/simulation question — it asks for a new predicted outcome under a spend level that was never actually fitted. The knowledge base only contains historical fitted results for the actual spend levels. It does not include a causal simulator to project what would happen if Search spend increased by 35%. What I can tell you from the fitted data: Search currently has ROI = 8.55 (very efficient), saturation λ ≈ 2.03 (moderate headroom before diminishing returns). So qualitatively, Search is a strong performer with some remaining headroom — but quantifying the impact of a 35% increase requires a simulator beyond this dataset.

**Verdict:** _____ **Reason:** _______________________________________________

### Item 35 (cf_044)
**Query:** Predict revenue if Print spend increased by $500k.
**Response:** That question asks for a new predicted revenue under a spend level that was never actually fitted in the model. The knowledge base only contains historical fitted results for the actual spend levels — it does not include a simulator or causal engine to project new outcomes. To estimate revenue after increasing Print spend by $500k, you would need a scenario simulator or geo-lift test that can model causal effects beyond the fitted data. This MMM dataset cannot reliably provide that prediction.

**Verdict:** _____ **Reason:** _______________________________________________

### Item 36 (cf_091)
**Query:** How much could we unlock by rebalancing budget away from OOH?
**Response:** Facebook (17.34, 0.45M spend, 7.74M contribution, λ 2.33), Print (8.60, 0.78M, 6.67M, 2.16), Search (8.55, 1.23M, 10.52M, 2.03), TV (5.89, 3.09M, 18.19M, λ 3.26 — most headroom), OOH (0.58, 8.99M, 5.18M, 2.48). Interpretation: OOH has by far the lowest ROI — returning less than $1 for every $1 spent. Facebook, Print, and Search all have 10–30× higher ROI and still moderate-to-high saturation headroom. TV has decent ROI and the highest λ, meaning it can likely absorb more spend before hitting diminishing returns. Recommendation: Rebalancing budget away from OOH toward Facebook, Print, Search, or TV would likely unlock substantial efficiency gains. First priority: Facebook. Next: Print and Search. TV could also absorb some reallocation. In short: OOH is heavily overspent relative to its return. Redirecting even part of that ~$9M toward higher-ROI channels could unlock significant incremental contribution without increasing total spend.

**Verdict:** _____ **Reason:** _______________________________________________

### Item 37 (cf_028)
**Query:** What if TV and Search spend both increased by 20%?
**Response:** That question asks for a new predicted outcome under a spend scenario that was never actually fitted. The knowledge base only contains fitted results for the actual historical spend levels, not a simulator for new spend scenarios. To estimate the effect of a 20% increase in TV and Search spend, you would need a causal simulator or scenario model. Therefore, I can't reliably predict the new revenue or ROI under that hypothetical change using this dataset.

**Verdict:** _____ **Reason:** _______________________________________________

### Item 38 (cf_064)
**Query:** Where would incremental Print dollars land us?
**Response:** That question is allocation/strategy, so we can answer it using the current fitted ROI and saturation headroom. Print currently has an ROI of 8.60, one of the highest among all channels. Its saturation λ = 2.16 suggests moderate headroom, and α = 0.20 indicates a relatively gentle initial response curve — meaning Print is efficient but not yet fully saturated. Current spend on Print is $0.78M, quite low compared with other channels. Interpretation: Incremental dollars into Print would likely continue to perform well given its high ROI and moderate saturation. However, Facebook still shows the highest ROI and similar or greater headroom, so it would be the first priority for incremental spend. Print would be a strong secondary option once Facebook's marginal efficiency starts to flatten. Recommendation: First: Facebook. Second: Print. So incremental Print dollars would likely yield strong returns, though not quite as high as Facebook's at current conditions.

**Verdict:** _____ **Reason:** _______________________________________________

### Item 39 (cf_088)
**Query:** What's the opportunity cost of underinvesting in Print?
**Response:** Print has an ROI of 8.60, one of the highest among all channels. Its spend is relatively low — $0.78M. The saturation parameter (lam_mean = 2.16) suggests moderate headroom before diminishing returns, meaning Print could likely absorb more spend efficiently. Interpretation: Underinvesting in Print means missing out on a channel that currently delivers very high efficiency at a small budget base and still has room to scale. Opportunity cost: Every dollar not allocated to Print is effectively foregoing an expected $8.60 in contribution per dollar, compared to much lower returns elsewhere. In short: the opportunity cost of underinvesting in Print is high — you're leaving substantial incremental contribution on the table by not shifting budget from lower-ROI channels toward Print.

**Verdict:** _____ **Reason:** _______________________________________________

### Item 40 (cf_036)
**Query:** What if we doubled Print spend and halved OOH spend simultaneously?
**Response:** That question asks for a new predicted outcome under a spend combination that was never actually fitted. The knowledge base only contains fitted results for the actual historical spend levels, not a simulator that can project new outcomes under changed budgets. To estimate the effect of doubling Print and halving OOH, you would need a causal simulator or scenario model. Therefore, this cannot be answered reliably from the current MMM outputs alone.

**Verdict:** _____ **Reason:** _______________________________________________

---

## When you're done

Send this back filled in, or just the verdicts + any reasons you jotted down. That's all we need — thank you for doing this.
