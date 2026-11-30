# 01 Research — "Your Rent Was Set by a Number You Never Saw"

Lever Theory long-form pilot (6–9 min). Research date 2026-11-26. All source access 2026-11-26.
Topic: revenue-management software for apartment rents, the federal case against RealPage, and what the
November 2025 settlement did and did not change.

**Legal-status rule for the script.** Everything from a complaint is an allegation and is written here as
"the DOJ alleged" / "the complaint says", tagged `quoted`. Nothing in this file is a finding of liability.
The court has not tried the remaining claims. The settlement contains no admission. Where RealPage's own
words are used, they are quoted.

---

## A. The mechanism

**C1. The complaint says each AIRM/YieldStar client agrees to hand over lease-level data that is nonpublic and "updated nightly".** Fields named: effective rent net of discounts, rent discounts, rent term, lease status, unit layout and amenities, plus counts of prospective renters who visited or applied. Kind: quoted. Sources: S2. Confidence H. Allegation (complaint ¶18).

**C2. The complaint says the data pool is far larger than the pricing customer base: over 16 million units flow in through OneSite, Performance Analytics with Benchmarking and Business Intelligence, against "approximately 3 million units" priced by AIRM and YieldStar.** Kind: quoted. Sources: S2. Confidence H. Allegation (complaint ¶24); "16 million" and "3 million" are the complaint's figures.

**C3. The complaint says RealPage also runs a phone-survey product: "over 50,000 monthly phone calls" collecting occupancy, effective rents and concessions, covering "over 11 million units and approximately 52,000 properties".** Kind: quoted. Sources: S2. Confidence H. Allegation (complaint ¶27).

**C4. The complaint says the model works in three stages: training on millions of executed leases (retrained "three to four times per year"), a per-floor-plan recommendation, then unit-level prices.** Kind: quoted. Sources: S2. Confidence H. Allegation (complaint ¶¶39–40, 52).

**C5. The complaint says a "market range chart" built from competitors' executed leases sets a hard floor: the software "will not recommend a rent below the market minimum", while the market maximum is only a "soft ceiling".** Kind: quoted. Sources: S2. Confidence H. Allegation (complaint ¶43). This is the single most load-bearing mechanism claim in the video.

**C6. The complaint says a new floor-plan recommendation is generated "daily" — "this process repeats for every floor plan in the client's property, every night".** Kind: quoted. Sources: S2. Confidence H. Allegation (complaint ¶51).

**C7. The complaint says RealPage's own acceptance metric (final price within 1% of recommendation) averaged 40–50% nationally for new leases from January 2017 to June 2023; widen to 2.5% and "nearly 60%" of final prices qualify, to 5% and "more than 85%" do.** Kind: quoted. Sources: S2. Confidence H. Allegation (complaint ¶71). Use the 1% definition when quoting 40–50%, or the numbers look contradictory.

**C8. The complaint says auto-accept shipped with defaults of a 3% daily and 8% weekly change, and that internal guidance told staff "AUTO ACCEPT should be confirmed as 'on'".** Kind: quoted. Sources: S2. Confidence H. Allegation (complaint ¶¶65–66).

**C9. The complaint says declining is deliberately harder than accepting: bulk acceptance is allowed, but every rejection needs written "specific business commentary" and can be escalated to the property manager's supervisor.** Kind: quoted. Sources: S2. Confidence H. Allegation (complaint ¶¶61–63). One client's words in the complaint: the design was "almost like we made it hard to do anything but" accept.

**C10. The complaint says lease-expiration management "can only raise prices" and never lowers one, and that a "market seasonality" setting uses competitors' future vacancies; one large landlord was said to use it at 98% of its properties.** Kind: quoted. Sources: S2. Confidence H. Allegation (complaint ¶¶54, 148–149). Answers loop Q2 (why recommendations rise when occupancy falls).

**C11. The complaint describes three asymmetric guardrails: revenue protection cuts the target number of leases instead of the price; "sold-out" mode recommends the highest competing rent (moved to "100% of comps" in 2022); and a "governor" keeps the recent price when the model wants a cut.** Kind: quoted. Sources: S2. Confidence H. Allegation (complaint ¶¶135–141).

**C12. Complaint quotes: "avoid the race to the bottom in down markets"; "curbs [clients'] instincts to respond to down-market conditions"; "outperform the market 2-7% year over year".** Kind: quoted. Sources: S2. Confidence H. Allegation (complaint ¶¶20, 125, 127). Bracket word corrected to "[clients']" per the fact-check (complaint line 1635). The "race to the bottom" phrase is quoted from the filing, not from a journalist. Facts checked 2026-11-26.

**C13. RealPage's own position page states the opposite mechanism: recommendations go "up, down, or no change", it "never recommends that a customer withhold vacant units", and customers "always have 100% discretion to accept or reject".** Kind: quoted. Sources: S5. Confidence H. Vendor's own statement, undated page, read 2026-11-26.

---

## B. The case record

**C14. On 2024-08-23 the DOJ and eight states (CA, CO, CT, MN, NC, OR, TN, WA) sued RealPage in M.D.N.C., No. 1:24-cv-00710, alleging Sherman Act §1 and §2 violations.** Kind: quoted. Sources: S1, S2. Confidence H. Complaint filed 08/23/24, 115 pages; "at least 80 percent" of the revenue-management market alleged, "according to its own estimates" (complaint ¶¶11, 14).

**C15. On 2025-01-07 the DOJ and state co-plaintiffs (now 10) filed an amended complaint adding six landlords who together "operate more than 1.3 million units in 43 states and the District of Columbia".** Named: Greystar, LivCor, Camden, Cushman & Wakefield/Pinnacle, Willow Bridge, Cortland. Kind: quoted. Sources: S6, S8. Confidence H. Allegation. Pinnacle's own decree followed on 2026-09-04, the last of the landlord settlements.

**C16. The landlord settlements are conduct-only, not cash: Cortland (over 80,000 units in 13 states) agreed in January 2025 to stop using competitors' data and to price only under a monitor; Greystar, "the largest landlord in the United States" managing "almost 950,000 rental units", signed a non-monetary decree on 2025-08-08.** Kind: quoted. Sources: S6, S7. Confidence H. Neither release states a payment.

**C17. Nine states separately extracted $7,000,000 from Greystar in November 2025, and the consent judgment says the payment "is not a penalty".** Kind: quoted. Sources: S9, S10. Confidence H. California AG release 2025-11-18; consent judgment §IV.A. The judgment also records dismissal "without any finding or admission of wrongdoing or liability".

**C18. The DOJ's proposed settlement with RealPage was filed 2025-11-24 and requires it to stop using competitors' nonpublic data at runtime, train only on data aged at least 12 months, model no geography narrower than a state, remove features that limited price decreases or aligned pricing, stop market surveys, and accept a court-appointed monitor.** Kind: quoted. Sources: S3. Confidence H. Tunney Act comment period 60 days; court may enter judgment if in the public interest.

**C19. The final judgment against RealPage was entered on 2026-05-19.** Kind: quoted. Sources: S11. Confidence H. Stated in the Final Judgment itself (Doc. 194, entered 2026-05-19) and recited in the court's 2026-09-30 memorandum opinion, which is Doc. 223 (corrected 2026-11-26; Doc. 194 is the judgment, not the opinion).

**C20. The decree contains no money and does not reach everything alleged: it covers "Revenue Management Product(s)" but not the OneSite / Benchmarking / Business Intelligence data collection that the complaint says reaches over 16 million units, it lets RealPage keep and train on data it already holds, and it expires seven years after entry with the US able to move to terminate after four.** Kind: quoted. Sources: S11. Confidence H. This is Judge Osteen's characterization of the decree, not a party's.

**C21. RealPage states the deal carries "no financial penalties, damages, or findings or admissions of wrongdoing", and its counsel said "while we deny any wrongdoing" the company's use of "aggregated and anonymized nonpublic data ... has led to lower rents, less vacancies, and more procompetitive effects".** Kind: quoted. Sources: S4. Confidence H. Company press release dated 2025-11-24.

**C22. RealPage's response to the original suit was that the claims are "devoid of merit and will do nothing to make housing more affordable".** Kind: quoted. Sources: S5. Confidence H.

**C23. On 2026-09-30 the court denied RealPage's and the remaining landlords' motions to dismiss, holding the complaint plausibly states §1 and §2 claims; this is a pleading-stage ruling, not a finding of liability.** Kind: quoted. Sources: S11. Confidence H. Memorandum opinion, Doc. 223, Judge Osteen; Camden, Pinnacle and Willow Bridge remain; Greystar and LivCor motions denied as moot.

**C24. The private renters' case is MDL No. 3071, M.D. Tenn. (Judge Crenshaw): final approval on 2026-10-15 of a $359,925,000 fund across 41 settling landlord defendants, in two tranches of $141,800,000 and $218,125,000.** Kind: quoted. Sources: S12, S13. Confidence H. Settlement class: anyone who paid rent at a property licensed to RealPage's RMS, LRO, YieldStar or AIRM from 2018-10-18 to 2025-11-21; claim deadline 2027-01-29.

**C25. RealPage itself is not a settling defendant in the renters' MDL; the fund is landlord money, not vendor money.** Kind: quoted. Sources: S12, S13. Confidence M. RealPage is not among the 41 named settling defendants on the settlement site (verified 2026-11-26); a news report also lists it among the remaining defendants. The named non-settling list and the class-certification motion were dropped from this claim on 2026-11-26 — neither could be verified in an opened source.

**C26. Greystar's share of the first tranche was $50,000,000.** Kind: quoted. Sources: S22. Confidence M. News report of a court filing; the settlement site gives only the aggregate.

---

## C. Scale, and why rent is the backdrop

**C27. RealPage holds "at least 80 percent" of commercial revenue management software "according to its own estimates"; a 2023 sales pitch in the complaint put it at "80% to 85% of the market share with the closest competitor around 12% (<750K units)".** Kind: quoted. Sources: S2. Confidence H. Allegation quoting RealPage documents (complaint ¶¶11, 14, 211).

**C28. The complaint says RealPage's own 2023 figure was "approximately 4.8M units on revenue management", while advertising "~17mm units" of data.** Kind: quoted. Sources: S2. Confidence H. Allegation (complaint ¶162). Different from the 3M figure in ¶24; both are in the filing and neither should be smoothed into the other.

**C29. The White House Council of Economic Advisers estimated algorithmic pricing cost renters in algorithm-using buildings "$70 a month, or 4% of rent, on average nationally", about $3.8 billion in 2023, and that the products are "used in at least 10% of all rental units nationally" and "nearly 1 in every 4" multifamily units.** Kind: measured. Sources: S14. Confidence H. CEA's own caveat: an approximation from metro-level data, "informative of the magnitude of cost averages, rather than as precise values".

**C30. In the same CEA report the administration names the cause: "the root cause of high housing costs is the under-supply of housing".** Kind: quoted. Sources: S14. Confidence H. Must appear in the video; it is the fairest single sentence in the file.

**C31. Shelter inflation is still running: the CPI shelter index rose 0.3% in October 2026 and accounted for "over thirty percent" of the monthly all-items increase, with the rent index up 0.2%.** Kind: measured. Sources: S16. Confidence H. BLS could not publish 12-month changes for October 2026 because October 2025 data were lost to the appropriations lapse — do not put a 12-month shelter number on screen.

**C32. The complaint says the average American household puts "more than one-third of its monthly income" into housing, and that 12.1 million households were severely burdened (over half their income on gross rent) in 2022.** Kind: quoted. Sources: S2. Confidence H. Allegation, but sourced in the filing to Census-era figures.

**C33. The complaint says local landlord concentration is high: in 445 zip codes across 109 metro areas, five or fewer landlords manage more than half the multifamily units.** Kind: quoted. Sources: S2. Confidence H. Allegation (complaint ¶77). This is the "why one model matters" number.

---

## D. Local bans and state laws

**C34. San Francisco's ordinance (Admin. Code §37.10C, Ord. 224-24) took effect 2024-10-14: it is unlawful to sell or use an "algorithmic device" that uses non-public competitor data, with up to $1,000 per violation and each unit-month counted separately.** Kind: quoted. Sources: S18, S19. Confidence M. The prohibition, the private right of action and the $1,000-per-violation figure are confirmed by S18; the ordinance numbers 224-24 and 169-25 and the exact effective dates 2024-10-14 and 2025-10-06 are attributed to the S18/S19 compilations only, because S17 (sf.gov) was unreachable by page fetch, curl and Wayback (2026-11-26).

**C35. By mid-2026 the map is: San Francisco (Oct 2024), Philadelphia (Feb 2025), Providence (May 2025), San Diego (Jun 2025), Jersey City (Jun 2025), Seattle (Jul 2025), Hoboken (Jul 2025), King County (Oct 2025), Berkeley (Jan 2026), Spokane (Jan 2026), Portland (Feb 2026), Minneapolis (Mar 2026), Santa Ana (Apr 2026), West Hollywood (Jun 2026), Evanston (Jul 2026), Rockville (Jan 2027).** Kind: measured. Sources: S18, S19. Confidence M. Compiled from a law-firm table and an industry tracker; individual dates not re-read at source.

**C36. New York's S7882 (signed October 2025, Gen. Bus. Law §340-b) makes it unlawful to set rents from software performing a "coordinating function" — collecting prices or supply from two or more unrelated owners, processing them computationally, and recommending rents or occupancy.** Kind: quoted. Sources: S21. Confidence H. Verified in S21 (Venable alert); S20 itself returned 403 and is not archived.

**C37. On 2026-09-29 a federal judge preliminarily enjoined enforcement of §340-b(3) on First Amendment grounds, calling it "undiscerning in targeting software without regard to its use of public versus non-public data", while leaving §340-b(2) — facilitating an agreement not to compete — in force.** Kind: quoted. Sources: S21. Confidence H. Judge Caproni, S.D.N.Y., No. 25-cv-9847; "marginally" likely to succeed; the state asked for reconsideration on 2026-10-13. The ban is on hold, not struck down. Read via S21; S20 (Justia) was 403-blocked.

**C38. New Jersey's FAIR Act (A3497) was the fourth state law, with an effective date of 2027-07-01; an industry tracker counts five states (CA, CT, CO, NJ, NY) and eighteen localities with such rules.** Kind: measured. Sources: S19. Confidence M. Trade-association count, not a government tally.

---

## E. The other side

**C39. RealPage says the software covers a much smaller share than alleged — "less than 7% of rentals nationwide" — and that acceptance is "far lower than has been falsely alleged", "less than half the time".** Kind: quoted. Sources: S5. Confidence H. Vendor statement, December 2024, responding to its motion to dismiss.

**C40. RealPage's answer to the CEA estimate: the report "never contacted RealPage" and is "riddled with flawed assumptions", because it assumes "all property managers are setting coordinated rents".** Kind: quoted. Sources: S5. Confidence M. Verified on RealPage's own site; S15 (Axios) was not opened, so the quote is cited to the company's statement.

**C41. The best academic study finds both effects: in markets with full adoption, average rent was 3.0% higher than in markets with none, with lower occupancy — but adopters also cut prices and gained occupancy during 2008–2010, which is what good pricing software should do.** Kind: measured. Sources: S23. Confidence H. Calder-Wang & Kim, working paper (Feb 2024), 50 metros, 2005–2019, ~34% of units adopted by 2019.

**C42. The same paper's structural conduct test does not establish coordination: "a model of own-profit-maximization is favored over a model of full coordination in the Seattle market regardless of non-adopter sophistication", though coordination is favoured if non-adopters are assumed near-optimal.** Kind: measured. Sources: S23. Confidence H. Working paper, one metro for the conduct test; not peer-reviewed. This is the strongest honest counterweight and belongs in the video.

**C43. The judge who paused New York's ban wrote that RealPage's current recommendations are "formulated using almost exclusively publicly available data", that "there is nothing untoward about considering prices charged by competitors", and that the state's fit argument was "bare bones".** Kind: quoted. Sources: S21. Confidence H. All three quotes read in S21 (Venable's account of the opinion); S20 itself was 403-blocked. Her framing of the statute's overbreadth, not a finding about the old product.

**C44. Reported acceptance rates conflict by an order of magnitude: ProPublica reported in 2022 that managers accept recommendations "up to 90% of the time", against the complaint's 40–50% on a 1% definition.** Kind: quoted. Sources: S23. Confidence M. The 90% figure is cited in the academic paper's background, not measured there; do not present either as the true rate.

---

## F. UNVERIFIED

- Whether rents fell, in any market, after the RealPage decree took effect (no post-2026 rent data analysed).
- Any adjudicated effect size for this conduct: no court has found liability; the CEA's $70 is an estimate, the 3.0% is a working paper.
- Whether any named landlord defendant admitted the conduct alleged (all settlements state no admission).
- How many individual renters are in the MDL settlement class (only the class definition and fund size are published).
- RealPage's current product behaviour after the May 2026 judgment — described by a judge and by the company, not independently tested.
- The exact count of state and local bans (industry tracker only; no government tally located).
