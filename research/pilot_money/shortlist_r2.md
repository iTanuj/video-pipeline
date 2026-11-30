# Lever Theory — money-psychology pilot shortlist, round 2

Date: 2026-11-26. Supersedes `research/pilot_money/shortlist.md` (round 1 rejected: topics were too well known).
Format: long-form 6–9 min, faceless, lt-money style (Swiss grid, giant numbers, one orange accent, pencil notes, pictograms).

**The bar for this round.** Every topic had to pass four tests:
1. **Surprise** — a money-video regular still says "wait, what?", and the lever is being done *to* them.
2. **Proof** — the core claim sits on a document I opened (court filing, agency release, 10-K, peer-reviewed paper, lottery rule change). Allegations are labelled as allegations.
3. **Demand** — live search shows 100k+ views on adjacent content, and no big channel owns this exact mechanism.
4. **Drawable** — numbers, grids, ledgers, receipts, pictograms. No faces, no logos as art.

## Screening note (read before the table)

Two rounds of `yt-dlp` searches produced a clear pattern, and it changed the packaging:

| framing of the video | example result |
|---|---|
| broad question ("why is rent so expensive") | More Perfect Union 841,335 · CNBC medical bills 3,904,074 |
| the exact hidden mechanism | 6–68 views, dozens of channels, all tiny |

So "no big channel owns the angle" is not automatically good news — it often means nobody watched it. Every topic below is packaged with a **broad, high-demand framing in the title** and pays the mechanism out inside the video. The 4th column of the table says which adjacent video proves the demand.

Competition method, live on 2026-11-26:
`yt-dlp --flat-playlist -J --playlist-end 10 "ytsearch10:<words>"`, top 5 in search order, two phrasings per topic plus one broad adjacent query.
`n/a` = YouTube returned no view count for that result.

## Ranking

| rank | title | thumbnail_text | lever | why fresh | demand signal | competition | score |
|---|---|---|---|---|---|---|---|
| 1 | Your Rent Was Set by a Number You Never Saw | SAME NUMBER, 50 TOWERS | Competing landlords fed their real leases into one model, and the model priced everyone | The specific claim — rent computed from a rival's lease data, settled by DOJ in Nov 2025 with no money and no admission | Breaking Points 97.5k on the lawsuit; "why is rent so expensive" 841k | RealPage angle max 36.8k (Democracy Now); nobody big owns the mechanism | 5 |
| 2 | The Bill That's Cheaper If You Don't Use Insurance | $1,600 CASH | The hospital's cash price can sit *below* the rate your insurer negotiated, and you never see both columns | Everyone knows bills are high; almost nobody has read the two columns in the same hospital's price file | CNBC 3.9M and Vox 6.5M on why bills are high | Cash-vs-negotiated gap: max 12.5k; open | 5 |
| 3 | Two Carts, Same Groceries, Different Price | SAME CART | Your price is a forecast of your willingness to pay, assembled from your clicks and your abandoned cart | The FTC got the vendors' own documents in 2025, and New York now forces a label that names the mechanism | Chris the Producer 1.4M on gaming pricing algorithms | On-topic all under 3.7k; NY's 2025 law is barely covered | 4 |
| 4 | They Made the Jackpot Harder to Win on Purpose | 1 IN 292M | A lottery sells the jackpot, so it lengthens your odds until the number on the sign is big enough to sell | "Lottery is a bad bet" is old; the 2015 trade (odds +67%, second prize halved, $50k third prize to compensate) is in the operators' own releases | 60 Minutes AU 3.7M · WIRED 2M on lottery maths | Exact angle exists as a 12.1k video (Criminal Grid); small channel, beatable | 4 |
| 5 | Your Car Loan Has Two Interest Rates | DEALER PICKS | The dealer may raise the rate the bank already approved and keep ~75% of the increase | People know dealers earn on financing; almost none know it is a discretionary markup on the approved rate, on 78% of loans | Marcus Explains 197k · CarEdge 182k on dealer profit | On-topic all under 68 views; open | 4 |

---

## 1. Your Rent Was Set by a Number You Never Saw

*Source: new idea (mine), not in the seed list.*

**Promise.** Rent in thousands of buildings moved together, because the software read every landlord's leases at once.

**Lever.** When competing landlords send their real rents into one model, the number that comes back is a "market rent" set by a cartel that never meets.

**Why fresh.** A viewer who has watched rent-crisis videos knows rents are high and knows landlords are big. What they have not heard: the renewal number was computed from a competitor's lease-level data, updated nightly, and the federal case ended in November 2025 with a monitor, no fine and no admission.

**Thumbnail picture.** Twelve identical towers on a Swiss grid, each carrying the same rent tag; one orange line runs from all twelve to a single laptop.

**Hook (0–15 s).** "In 2024 the Justice Department sued a software company over the way apartments get priced. The allegation is narrow and strange: competing landlords sent their real rents into one model, and the model sent a number back to all of them. Your rent was in that set."

**Loops.**

| id | question | planted | paid |
|---|---|---|---|
| Q1 | How can software know my landlord's costs? | 0:40 | 3:10 |
| Q2 | Why does the recommended rent go up when occupancy falls? | 1:20 | 5:20 |
| Q3 | What did the November 2025 settlement actually change? | 0:15 | 6:40 |

**Chapters.**

| # | title | re-hook at the boundary |
|---|---|---|
| 1 | The renewal letter | "That number was not calculated from your building alone." |
| 2 | What the complaint says | "The filing names the data: effective rent, discounts, occupancy, lease dates." |
| 3 | The nightly upload | "Every night, each landlord's leases went in. Every morning, a price came out." |
| 4 | "Avoid the race to the bottom" | "That phrase is in the government's own press release, quoting the company." |
| 5 | November 2025 | "The fix was a set of data rules and a monitor. No fine, no admission." |
| 6 | The number you can still check | "You can ask what your renewal was based on. Here is the sentence to use." |

**Ending.** "The government did not prove that rents fell by a number. It proved the inputs were shared. That is the lever: competition needs landlords not to know each other's prices, and the software knew all of them."

**Key claims.**

| # | claim | source (opened) | exact figure |
|---|---|---|---|
| 1 | DOJ and eight states sued RealPage on 2024-08-23, alleging Sherman Act §1 and §2 violations | https://www.justice.gov/opa/pr/justice-department-sues-realpage-algorithmic-pricing-scheme-harms-millions-american-renters | 8 states + DOJ; M.D.N.C. No. 1:24-cv-00710 |
| 2 | The complaint alleges competing landlords share nonpublic lease-level data (effective rent, discounts, occupancy) that is "updated nightly" to generate recommendations for rivals | https://www.justice.gov/atr/media/1365471/dl | complaint ¶¶15–19; 115 pages |
| 3 | RealPage's share of commercial revenue management software is about 80% | https://www.justice.gov/usao-mdnc/pr/justice-department-sues-realpage-algorithmic-pricing-scheme-harms-millions-american | "approximately 80% market share" |
| 4 | A RealPage executive, quoted by DOJ: "there is greater good in everybody succeeding versus essentially trying to compete against one another in a way that actually keeps the entire industry down" | https://www.justice.gov/opa/pr/justice-department-sues-realpage-algorithmic-pricing-scheme-harms-millions-american-renters | verbatim quote in release |
| 5 | The proposed final judgment (2025-11-24) bars runtime use of competitors' nonpublic data, limits training data to records aged ≥12 months and not from active leases, bans geographic modelling narrower than state level, and imposes a court-appointed monitor | https://www.justice.gov/opa/pr/justice-department-requires-realpage-end-sharing-competitively-sensitive-information-and | 12 months; state level; monitor |
| 6 | RealPage denies wrongdoing: "no findings or admissions of liability", no financial penalty | https://www.realpage.com/news/realpage-reaches-settlement-with-us-department-of-justice | "no financial penalties, damages, or findings or admissions" |

**Competition.**

| query | top 5 (channel, views) |
|---|---|
| realpage rent algorithm landlords | Democracy Now! 36,846 · The Property Files 280 · Careless 205 · Greed Explained 21 · Sand That Thinks 6 |
| landlords collude rent algorithm lawsuit | Breaking Points 97,510 · Democracy Now! 36,846 · Uncivil Law 3,671 · Krusha Bhatt 67 · The Antitrust Insider 55 |
| why is rent so expensive (adjacent) | More Perfect Union 841,335 · Zero1 845,486 · FEE 199,367 · Finshots 73,939 |

Verdict: demand is proven at the broad framing, the exact mechanism is unowned, and the top on-topic video is a 15-minute news clip, not an explainer.

**Visuals (3 lt-money moments).**
1. **The grid of towers.** 40 towers, identical, one rent tag repeated; a single orange line to a laptop. Scale contrast: the towers fill the frame, the laptop is postage-stamp size.
2. **The nightly ledger.** Rows of leases, one column headed "shared"; the column ticks to yes down the page in orange while a clock runs.
3. **The decree checklist.** Six lines from the settlement, three struck through, "monitor" circled in pencil.

**Risk.** The case is a set of allegations that ended in a consent judgment with no admission. The script says "the DOJ alleges" for every pre-settlement fact, "the court has not ruled on the merits", and gives RealPage's denial in its own words. No percentage claim about how much rents rose — the government did not prove one, and a landlord-defendant case is still live. Company name in plain text, no logo drawn.

**Score.** 5 — one mechanism, a federal filing, an ending with a date, and a visual system that is a grid by nature.

---

## 2. The Bill That's Cheaper If You Don't Use Insurance

*Source: new idea (mine), not in the seed list.*

**Promise.** Hospitals publish two prices for the same procedure, and sometimes the one without your insurance card is lower.

**Lever.** The rate your insurer negotiated is not the lowest price in the building; the hospital's own cash price can sit below it, and the gap survives because you are never shown both columns.

**Why fresh.** The standard story is "insurance gets you a discount". The price-transparency files say something narrower and stranger: the same hospital will quote a cash payer less than it quotes the insurer, and in about one case in seven, less than *every* insurer it deals with.

**Thumbnail picture.** Two receipts side by side: one stamped INSURANCE $5,000, one stamped CASH $1,600, orange pencil ring around the smaller total.

**Hook (0–15 s).** "Every US hospital has to publish a file listing its cash price for a colonoscopy and the price it agreed with each insurer. Pull the file and read the two columns. In a lot of hospitals the second number is the bigger one."

**Loops.**

| id | question | planted | paid |
|---|---|---|---|
| Q1 | Why would a hospital charge an insurer more than a person off the street? | 0:35 | 3:40 |
| Q2 | What does my deductible have to do with which column I pay? | 0:20 | 4:30 |
| Q3 | When does cash lose? | 1:10 | 5:30 |

**Chapters.**

| # | title | re-hook at the boundary |
|---|---|---|
| 1 | Two columns | "One building, one procedure, two totals, and you are only ever shown one." |
| 2 | The rule that published them | "Since January 2021 the file has been public. Almost nobody reads it." |
| 3 | Who sets each number | "One is negotiated with an insurer. The other the hospital writes alone." |
| 4 | Not always | "Across all procedures, cash is usually the higher price. That is the part the thumbnail leaves out." |
| 5 | The deductible test | "Insurance only beats cash after the deductible is gone." |
| 6 | The sentence to use | "Ask for the cash price in writing before the procedure is scheduled." |

**Ending.** "Two prices, one building, and the cheaper one is the one nobody offers you. The lever is not a discount. It is which column you are allowed to see."

**Key claims.**

| # | claim | source (opened) | exact figure |
|---|---|---|---|
| 1 | The CMS Hospital Price Transparency rule (effective 2021-01-01) requires hospitals to post payer-specific negotiated prices and discounted cash prices for 70 shoppable services | https://jamanetwork.com/journals/jama-health-forum/fullarticle/2827713 | 70 services; 300 shoppable listed |
| 2 | 15% of hospitals set their cash price below *all* of their commercial prices for those services | same | "15% of hospitals" |
| 3 | About 40% of US health care spending is shoppable | same | "Approximately 40%" |
| 4 | In almost half of the hospital-service cases studied, cash was below the median commercial negotiated price; median colonoscopy negotiated ≥$5,000 vs median cash ~$1,600 | https://doi.org/10.1377/hlthaff.2022.00977 (figures as reported by Johns Hopkins: https://carey.jhu.edu/news/hospital-care-cost-less-cash-copay) | ~47%; $5,000 vs $1,600 |
| 5 | Counter-finding, and the honest average: across 14 procedures at 1,599 hospitals, cash prices ran about 52% *above* negotiated prices (60% with controls) | https://pmc.ncbi.nlm.nih.gov/articles/PMC9464687 | +52% (95% CI 49–54%) |
| 6 | The exposure is not small: 26 million uninsured, and about a third of US workers are in high-deductible plans that make them cash payers until the deductible clears | https://jamanetwork.com/journals/jamanetworkopen/fullarticle/2787285 | 26 million |

**Competition.**

| query | top 5 (channel, views) |
|---|---|
| paying cash at hospital cheaper than insurance | Antonio J. Webb MD 12,469 · NBC News 8,046 · WSLS 10 3,764 · Direct Performance PT 1,019 · Moses Lake Pharmacy 79 |
| hospital bill cash price negotiate | Tyler Gardner 468,666 · AHealthcareZ 6,659 · Practical Edit 51 · cost BENEFITS analysis 12 · American Hospital Prices 9 |
| why hospital bills cost more with insurance (adjacent) | Vox 6,545,381 · CNBC 3,904,074 · CNBC 414,829 |

Verdict: the demand is enormous and the specific two-column comparison is unowned — the 468k video is a bill-negotiation how-to, not this mechanism.

**Visuals (3 lt-money moments).**
1. **Two receipts.** Same procedure code, two totals, the delta drawn as an orange bar between them.
2. **The national grid.** 1,000 hospital squares; 15% flip orange; a pencil note "cash < every insurer".
3. **The deductible bar.** A $5,000 column filling before a cent of insurance pays — the bar *is* the chapter.

**Risk.** Not medical or financial advice. The script says "shoppable, non-emergency, before the deductible is met" every time the comparison appears, keeps the +52% counter-finding, and ends on "ask for the cash price in writing", never "drop your insurance". Hospitals are described by category, not named as cheaters; the 47% and 15% figures are labelled as study results with dates.

**Score.** 5 — biggest surprise in the set that is still defensible in one sentence, and the strongest demand numbers.

---

## 3. Two Carts, Same Groceries, Different Price

*Source: seed angle, verified (the FTC surveillance-pricing study).*

**Promise.** Retailers buy a per-person guess at what you will pay, and one state just made them admit it on the price tag.

**Lever.** Your price is a forecast of your willingness to pay, assembled from your clicks, your location and your last abandoned cart — and it is not the price the next person sees.

**Why fresh.** "Different people pay different prices" is an old rumour. The new part is paper: the FTC obtained the vendors' own documents in 2025, and New York now requires the sentence "THIS PRICE WAS SET BY AN ALGORITHM USING YOUR PERSONAL DATA" next to the price.

**Thumbnail picture.** Two identical shopping carts; price tags $41 and $53; orange circle around the $12 gap.

**Hook (0–15 s).** "New York now requires a label on some prices, and it reads: this price was set by an algorithm using your personal data. That is the first time a government has made the mechanism say its own name out loud."

**Loops.**

| id | question | planted | paid |
|---|---|---|---|
| Q1 | What data does it actually use? | 0:30 | 2:50 |
| Q2 | Why does the same cart cost more on your phone than on your laptop? | 1:15 | 4:10 |
| Q3 | Does the label change what you pay? | 0:10 | 6:10 |

**Chapters.**

| # | title | re-hook at the boundary |
|---|---|---|
| 1 | The label | "One sentence, required by law, in the same font as the price." |
| 2 | What the FTC found in the documents | "The agency asked eight middlemen for their files. It got mouse movements." |
| 3 | The inputs | "Location, browsing, returns, abandonment — one at a time." |
| 4 | The pharmacy example | "The regular customer is the one who does not get the coupon." |
| 5 | The law and its hole | "New York wrote an exception list. Read the exceptions." |
| 6 | What you can still compare | "Two devices, two prices, one screenshot." |

**Ending.** "The price was never a fact about the product. It was a guess about you, sold to the seller. New York's label is the first time the guess has to introduce itself."

**Key claims.**

| # | claim | source (opened) | exact figure |
|---|---|---|---|
| 1 | The FTC sent 6(b) orders to eight intermediaries in July 2024 (Mastercard, Revionics, Bloomreach, JPMorgan Chase, Task Software, PROS, Accenture, McKinsey) | https://www.ftc.gov/news-events/news/press-releases/2024/07/ftc-issues-orders-eight-companies-seeking-information-surveillance-pricing | 8 companies |
| 2 | The January 2025 staff perspective names the inputs: precise location, browsing history, mouse movements, items left in a cart | https://www.ftc.gov/news-events/news/press-releases/2025/01/ftc-surveillance-pricing-study-indicates-wide-range-personal-data-used-set-individualized-consumer | "mouse movements"; "unpurchased in an online shopping cart" |
| 3 | FTC staff: the long-standing same-price-for-everyone model is being upended, and "every click, every mouse move ... is now catalogued" | https://www.ftc.gov/policy/advocacy-research/tech-at-ftc/2025/01/surveillance-pricing-update-work-ahead | verbatim |
| 4 | The staff document is not a finding of illegality and uses hypothetical examples | https://www.ftc.gov/system/files/ftc_gov/pdf/p246202_surveillancepricing6bstudy_researchsummaries_redacted.pdf | "does not reflect or suggest any assessment as to whether anyone has engaged in illegal conduct" |
| 5 | New York's disclosure law (GBS §349-a) took effect 2025-11-10; required text is fixed by statute; penalty $1,000 per violation | https://www.nysenate.gov/legislation/laws/GBS/349-A and https://ag.ny.gov/press-release/2025/attorney-general-james-warns-new-yorkers-about-algorithmic-pricing-new-law-takes | exact sentence; $1,000 |
| 6 | New York City's council approved a full ban on 2026-11-12: $150 / $300 / $1,000 escalating penalties, effective 120 days after it becomes law, awaiting the mayor's signature | https://council.nyc.gov/press/2026/11/12/3339/ | $150/$300/$1,000; 120 days |

**Competition.**

| query | top 5 (channel, views) |
|---|---|
| surveillance pricing same product different price | Vajiram & Ravi 3,679 · Under the Margin 6 · Sileo Inc 105 · USA/Behind the Price 9 · Chris the Producer 1,402,265 (adjacent) |
| why you pay more than the person next to you online | Retailure 231 · Uncovered Context 116 · Uncovered Context 59 · KDN_Finance 18 |
| (adjacent, same query) | Chris the Producer 1,402,265 |

Verdict: one 1.4M adjacent video proves appetite; every on-topic explainer is under 4k, and the 2025–26 law changes are barely covered.

**Visuals (3 lt-money moments).**
1. **Two carts, two tags.** One cart drawn twice, price tags $41 / $53, delta as an orange bar.
2. **The input ledger.** Twelve rows — location, device, cart, returns, time of day — each ticking to a check; the last row is blank and labelled "guess".
3. **The label, full frame.** The statutory sentence set small, then the price set giant, then the sentence again.

**Risk.** The FTC study is not an enforcement finding. The script says "FTC staff described" and "hypothetical examples", and never says a named retailer charges a specific person more. Intermediaries are named only as respondents. New York's disclosure rule is being challenged in court — say "in effect and under challenge", not "settled law". Date the NYC bill; it was awaiting signature at the time of writing.

**Score.** 4 — top-tier surprise and a real law as the third act, but the proof is a staff perspective, not a finding, which caps how hard the claim can land.

---

## 4. They Made the Jackpot Harder to Win on Purpose

*Source: seed angle, verified (Powerball 2015 matrix change).*

**Promise.** In 2015 Powerball added ten numbers and removed nine, and the jackpot got 67% harder to win — for the sign.

**Lever.** A lottery sells exactly one number, the jackpot, so it lengthens your odds until the jackpot is big enough to make you buy, and pays for the bigger sign with the prizes you had a real chance at.

**Why fresh.** "The lottery is a bad bet" is a known take and a boring one. The documented 2015 trade is not: the operators said in writing that jackpots were being hit too fast, lengthened the odds by 67%, made the $1M second prize twice as rare, and raised the third prize to $50,000 so the game still felt winnable.

**Thumbnail picture.** A giant orange 292,201,338; a small crossed-out 175,223,510 in pencil beside it; a $2 ticket at the bottom.

**Hook (0–15 s).** "On October 4th, 2015, Powerball added ten white balls and removed nine red ones. The jackpot got 67 percent harder to win. The ticket still cost two dollars, and the lottery said out loud why: bigger jackpots sell more tickets."

**Loops.**

| id | question | planted | paid |
|---|---|---|---|
| Q1 | Why would a lottery make its own game harder to win? | 0:25 | 3:00 |
| Q2 | What did players get in return? | 1:05 | 4:20 |
| Q3 | How big would the jackpot have to be to be worth the ticket? | 0:40 | 5:40 |

**Chapters.**

| # | title | re-hook at the boundary |
|---|---|---|
| 1 | Ten in, nine out | "The change is two numbers: 59 became 69, 35 became 26." |
| 2 | The sentence in the release | "The reason is written in the operators' own press release." |
| 3 | The trade | "Something had to be given back, and it was the third prize." |
| 4 | The number on the sign | "Jackpots are the advertisement. Odds are the cost of the advertisement." |
| 5 | Break-even arithmetic | "At $2 a ticket, the pool of all tickets costs $584 million." |
| 6 | What a ticket is | "You are not buying a chance at a number. You are buying the number." |

**Ending.** "The jackpot is not a prize the game stumbled into. It is the product, sized on purpose, and the odds are what it costs to make it big enough to sell."

**Key claims.**

| # | claim | source (opened) | exact figure |
|---|---|---|---|
| 1 | From 2015-10-04 the white-ball field went 59 → 69 and the Powerball field 35 → 26; price stayed $2 | https://louisianalottery.com/powerballs-matrix-changes-to-build-bigger-jackpots | 59→69; 35→26 |
| 2 | Jackpot odds went from 1 in 175.22M to 1 in 292.20M; overall odds improved from 1 in 31.85 to 1 in 24.87 | https://www.prnewswire.com/news-releases/powerball-to-get-more-bounce-in-october-300110327.html | 175.22M → 292.20M; 31.85 → 24.87 |
| 3 | The stated reason: "jackpots are consequently hit faster. This change will help produce those eye-popping jackpots that players have come to expect" — Louisiana Lottery president Rose Hudson | https://louisianalottery.com/powerballs-matrix-changes-to-build-bigger-jackpots | verbatim |
| 4 | The compensation: third prize $10,000 → $50,000, and a 10X Power Play multiplier whenever the advertised jackpot is $150M or less | https://apps.cio.ny.gov/apps/mediacontact/public/view.cfm?parm=64E5E64F-5056-9D0B-1A15E44ADBEA765F&backButton | $10,000→$50,000; 10X at ≤$150M |
| 5 | The $1M second prize became much rarer under the new matrix: 1 in 11,688,054, against about 1 in 5.15 million under the old 59/35 matrix (arithmetic: C(59,5) × 35/34) | same NY Lottery prize chart | 11,688,054 vs ~5,150,000 |
| 6 | Jackpots still start at $40M and drawings stayed on Wednesday and Saturday at 10:59 p.m. ET | https://nclottery.com/NewsBlogDetails/2015/10/4/Changes-to-Powerball-game-start-today | $40M |

**Competition.**

| query | top 5 (channel, views) |
|---|---|
| why lottery jackpots got bigger harder to win | Criminal Grid 12,122 · Zonomics 6,202 · Jackpot Whisperer 225,117 · WIRED 2,026,302 · 60 Minutes Australia 3,726,584 |
| powerball odds changed 2015 | CBS Mornings 7,214 · PBS NewsHour 4,616 · WBAL 1,824 · Magik Systems 2,127 · Jami Hassen 6 |

Verdict: one small channel (12.1k, 42 minutes) already has this exact angle. That is a demand proof and the bar to beat — the win has to come from packaging, the 67% number and the $50,000 compensation, not from the novelty of the topic.

**Visuals (3 lt-money moments).**
1. **The ball wall.** 292,201,338 dots at one dot per second = 9.3 years, drawn as a wall of dots with a single orange dot.
2. **The trade.** Ten white balls drop in, nine red balls are pulled out, and an odds bar stretches 175M → 292M in orange.
3. **The sign.** Jackpot digits growing while the odds fraction shrinks in the corner; both counters running at once.

**Risk.** Gambling. No encouragement, no "system", no number picks, and one responsible-gambling line at the close. No claim that sales rose after the change — I did not source it, so the intent quote does the work instead. "On purpose" means the documented design intent in the operators' release, not a conspiracy.

**Score.** 4 — clean, funny, extremely drawable, but a 12k video already sits on the angle and the topic carries gambling risk.

---

## 5. Your Car Loan Has Two Interest Rates

*Source: new idea (mine), not in the seed list.*

**Promise.** The bank quotes one rate; the dealer chooses the one you see, and keeps most of the difference.

**Lever.** The dealer is not the bank's salesman, it is a paid intermediary allowed to lift your rate above the bank's buy rate and keep most of the increase.

**Why fresh.** People know dealers make money on financing. Almost nobody knows the mechanism: a discretionary markup on a rate the lender already approved, present on 78% of dealer-arranged loans, worth about 43% of the buy rate, with roughly three quarters of it going to the dealer.

**Thumbnail picture.** One loan contract, two rate boxes marked 6.0% and 7.0%; an orange arrow runs from the higher box to a small desk pictogram.

**Hook (0–15 s).** "The bank approved you at six percent. You signed at seven. Nobody lied to you, and the difference went to the person who handed you the pen. That is not a rumour, it is a documented compensation structure."

**Loops.**

| id | question | planted | paid |
|---|---|---|---|
| Q1 | If the bank set the rate, who changed it? | 0:30 | 3:20 |
| Q2 | Why is the markup bigger on worse credit? | 1:10 | 4:40 |
| Q3 | What can you do before you sit down? | 0:15 | 6:00 |

**Chapters.**

| # | title | re-hook at the boundary |
|---|---|---|
| 1 | Six and seven | "Same bank, same buyer, same day. Two numbers." |
| 2 | Buy rate, sell rate | "One is the lender's floor. The other is the dealer's choice." |
| 3 | The reserve | "The dealer's cut has a name, and it is not a commission." |
| 4 | Who it lands on | "The markup is larger where the credit score is lower." |
| 5 | What the regulator did | "One lender was allowed to mark up 2.5 points. The average harm was over $200." |
| 6 | The one question | "Ask for the buy rate before you ask for the payment." |

**Ending.** "You cannot negotiate a number you do not know exists. The second rate is the lever, and it lives in a field the dealer fills in after the bank has already said yes."

**Key claims.**

| # | claim | source (opened) | exact figure |
|---|---|---|---|
| 1 | In dealer administrative data, 77.8% of loans are marked up (0.7% marked down); average markup 1.08 percentage points, about 43% of the buy rate | https://www.nber.org/system/files/working_papers/w28136/w28136.pdf | 77.8%; 1.08pp; 43% |
| 2 | Dealers receive about 75% of the markup revenue as "dealer reserve", on top of an average fixed payment of $70 per loan | same, and https://www.philadelphiafed.org/-/media/frbp/assets/events/2021/consumer-finance/fourth-biennial-conference-on-autolending/david_low_presentation.pdf | 75%; $70 |
| 3 | Markups are larger for buyers with lower credit scores and lower incomes | https://www.nber.org/system/files/working_papers/w28136/w28136.pdf | Table 1 |
| 4 | CFPB found one lender permitted dealer markups of up to 2.5 percentage points; affected borrowers paid on average over $200 more | https://www.consumerfinance.gov/archive/newsroom/cfpb-takes-action-against-fifth-third-bank-for-auto-lending-discrimination-and-illegal-credit-card-practices | 2.5%; $200 |
| 5 | CFPB tells consumers the dealer "may have an incentive to charge you more than the proposed buy rate" and that the rate is negotiable | https://www.consumerfinance.gov/ask-cfpb/can-i-negotiate-the-interest-rate-on-an-auto-loan-with-the-dealer-en-795 | verbatim |
| 6 | Only about 10% of new-car loans are financed directly with a bank or credit union; the rest run through the dealer | https://www.nber.org/system/files/working_papers/w28136/w28136.pdf | ~10% |

**Competition.**

| query | top 5 (channel, views) |
|---|---|
| car dealer interest rate markup reserve | Behind the Car Deal 56 · FinanceOffer 19 · Marginous 14 · KangCINO 7 · MoneyTech Daily 2 |
| how dealers make money on your car loan | Cents and Simplicity 68 · The Money Enigma 52 · The Finance Office 22 · Wealth Decoded 6 · MarbleHorse 6 |
| how car dealerships make money (adjacent) | Marcus Explains / Boss Talks Money 197,363 · CarEdge 182,302 · Explaining Economics 17,529 · Car Help Corner 16,176 |

Verdict: proven demand at the broad framing, zero ownership of the markup mechanism, and two 180k+ videos show the audience exists.

**Visuals (3 lt-money moments).**
1. **Two rate boxes.** One contract, two boxes, the delta drawn as a stack of coins sliding to a desk pictogram.
2. **The amortisation ledger.** $30,000 over 60 months at 6% vs 7%: $579.98 vs $594.04 a month, about $840 more in total (arithmetic, labelled as such).
3. **The 100-loan grid.** 100 dots, 78 turn orange, pencil note "marked up".

**Risk.** Markup is legal and no law requires disclosing the buy rate, so the script never calls it a crime or a scam. No disparate-impact claim: the CFPB's 2013 indirect-auto bulletin was voided by Congress in 2018, so that angle stays out entirely. The named lender appears only in the settled facts of its own 2015 order. Ends on a question to ask, not advice to walk away.

**Score.** 4 — the cleanest single mechanism in the set and a proven audience, but it is a negotiation story rather than a psychological one, and the visuals are more ledger than story.

---

## Killed

| angle | why it is out |
|---|---|
| **Starbucks holds billions of customers' money** (seed) | Demand fails hard. Six phrasings, top 5 each: best result 31 views, most under 20. The 10-K numbers are clean ($1,840.6M stored-value + deferred revenue at 2025-09-28) but nobody watches gift-card breakage, and a video about a balance-sheet line has no lever a viewer can feel. |
| **Clearing cookies won't get you a cheaper flight** (seed) | The honest finding is "clearing cookies does not reliably change the fare". That inverts the surprise: the payoff is "nothing happens", which is a debunk, not a lever. |
| **"Was $199" that never existed** (seed) | Closest to the round-1 pricing family the user rejected. The FTC Guides Against Deceptive Pricing are guidance, not evidence of a specific practice, and the case record is a patchwork of state settlements. Would need a named case with a filing to survive the proof test. |
| **Why most people overpay their taxes on purpose** (seed) | Fails surprise. "A refund is an interest-free loan to the government" is a cliché, and the IRS averages ($3k refund, ~3 in 4 filers) do not add a mechanism anyone has not heard. |
| **The $5 overdraft cap that Congress killed** (mine) | Strong story (CFPB final rule 2024-12-30, voided by P.L. 119-10 on 2025-05-09) but demand fails: on-topic videos max 13 views, and the only 100k+ result is an Indian business-overdraft explainer. Also politically framed, which fights the channel's neutral tone. |
| **Credit card rewards are paid for by cash customers** (mine) | Competition fails: Vox 1,910,900 ("Who actually pays for your credit card rewards?") and CNBC 1,515,743 already own the exact mechanism. Nothing to add. |
| **Your credit score sets your car insurance premium** (mine) | Demand fails as measured: top results 2,143 / 281 / 211 views, no 100k+ adjacent video in two phrasings. Real mechanism, no audience found. |
| **Title insurance protects the lender, not you** (mine) | Just under the bar: Ramsey 71,812 and Federal Title 42,221, no 100k+ result. Kept as a reserve for a later batch. |
| **A New York tax on your kitchen** (convenience-of-the-employer, mine) | Demand tops out at 66,278 (Efros Financial) and 39,407 (ABC News). Real, surprising, narrow — reserve. |
