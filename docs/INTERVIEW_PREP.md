# Interview Prep — how this project maps to what Google actually assesses

Google's Data Analytics curriculum teaches a **six-phase framework**: Ask → Prepare → Process → Analyze → Share → Act. Interviewers are trained on it. This project was built so that every phase has a concrete artifact you can point at.

Learn this table. It converts "here's my project" into "here's evidence against your own rubric."

| Phase | What they're checking | Your artifact | The one-liner |
|---|---|---|---|
| **Ask** | Can you frame a question that matters? | `README.md` headline | "Not *how full are the lakes* — *when BMC cuts water, are the lakes actually empty?* One is a dashboard, the other is a question with an answer." |
| **Prepare** | Do you assess data credibility? | `README.md` → "What does not exist, and how I know" | "I checked Wayback coverage on four sources before committing. One had zero snapshots. I found that at hour three, not day three." |
| **Process** | Can you clean and validate? | `06_build_db.py`, `validation_report.json` | "Eight integrity checks, all passing, including a reconciliation of per-lake capacity to BMC's published total — agrees to 0.002%." |
| **Analyze** | SQL competence, correct aggregation | `sql/01`–`06` | "Six queries. The central one joins events to storage-on-that-date and flags rows where the reading isn't contemporaneous." |
| **Share** | Visualization + stakeholder communication | `dashboard/`, `docs/risk_brief.md` | "A dashboard for scanning and a half-page brief for someone non-technical. Different audiences, different artifacts." |
| **Act** | Is there a real recommendation? | Risk brief recommendation | "BMC should publish a cause code with every cut notice. Costs nothing, fixes a real trust problem." |

## ROCCC — their data-credibility acronym, applied

They may ask you to assess a source. Use their own vocabulary:

| | CWC bulletins | BMC via trackers | News event table |
|---|---|---|---|
| **R**eliable | Central government agency | BMC's official 6 a.m. reading | Mixed — 6 of 8 verified |
| **O**riginal | Yes, primary publisher | Republished, one hop | Secondary |
| **C**omprehensive | No — 2 of 7 lakes only | Yes, all 7, but snapshot only | No — record thins before 2019 |
| **C**urrent | **No — discontinued after May 2025** | Yes, daily | Current |
| **C**ited | Yes, per-file provenance | Yes | Yes, URL on every row |

**Say the weaknesses out loud.** "My best source fails the Currency test — CWC stopped publishing in May 2025, so I have no official 2026 series and had to fall back on news-reported BMC figures for the case study." That sentence demonstrates more competence than any chart.

---

## The four technical questions you must answer cold

**1. "Why weekly, not daily?"**
> CWC publishes weekly. BMC publishes daily but archives nothing — I checked the Wayback Machine for four tracker sites and got zero, nine, nine, and no dated pages. A multi-year daily per-lake series does not exist publicly. Weekly is what exists, and it's sufficient because cuts are announced on a scale of weeks.

**2. "Why only Bhatsa historically, not all seven lakes?"**
> CWC's bulletin covers Bhatsa and Vaitarna. The other five are municipal reservoirs, not irrigation-department ones, so no central agency publishes them. Bhatsa is 49.5% of system capacity and the reservoir named in BMC's own reason for the July 2026 cut, so if I could only have one, it's the right one.

**3. "What's the difference between gross and useful storage?"**
> CWC lists Bhatsa's live capacity as 0.942 BCM — 942,000 ML. BMC lists its useful capacity as 717,037 ML. Same reservoir, different denominators, because Bhatsa also serves irrigation and Thane's municipal draw. Mix them and you get percentages that look plausible and are wrong. Every figure in my project is computed against its own source's denominator, and the data dictionary warns against combining them in three places.

**4. "Can you predict the next water cut?"**
> No, and I don't claim to. Eight events cannot support a model. The contribution is classification — I showed that cuts come from three distinct causes that currently reach the public as one message. If you want prediction, I'd need BMC's press-release archive or an RTI request to get the event count into the dozens.

---

## Behavioural questions — you have real stories

**"Tell me about a time the data fought you."** *(Your best story. Lead with this one.)*
> CWC publishes two unrelated weekly PDFs in the same directory with overlapping filenames — the Reservoir Storage Bulletin and a Flood Bulletin for the Lower Krishna Division. I matched on filename and downloaded 84 flood bulletins containing no reservoir table at all. I only caught it because my parser returned zero rows and I checked the actual bytes instead of trusting the URLs. The fix was a HEAD request on Content-Length — reservoir bulletins are about 1 MB, flood bulletins about 90 KB. One cheap discriminator, and it separated them perfectly. The lesson I took: a filename is not source identification.

**"A time you had to change approach mid-project."**
> My original plan assumed three to five years of daily per-lake data. I tested availability before building and found the main source had zero Wayback snapshots — the dataset didn't exist. Rather than interpolate news mentions into something that looked like a time series, I reframed the question to one the available data could actually answer: an audit of cut events against storage-on-that-date. The finding ended up stronger than the original plan's.

**"A time you pushed back on a requirement."**
> The original scope had zone-level risk scoring — ranking Mumbai's suburbs by exposure. I cut it. Mumbai's trunk mains blend water from several lakes before distribution, BMC applies cuts city-wide rather than by lake-of-origin, and no public data maps lakes to wards. Building it would have meant inventing the mapping and presenting it as measurement. I documented why it was cut and what data would make it real. A chart nobody can validate isn't analysis.

**"How do you handle uncertainty in data?"**
> Explicitly, in the schema. Every event row carries a `confidence` field — verified or reported — and a `stock_as_of` date separate from the event date. The 2018 event has an August stock reading against a November announcement, so my central query emits "STOCK NOT CONTEMPORANEOUS — do not interpret" rather than letting an unrelated number read as evidence. I'd rather a query refuse to answer than answer wrongly.

**"Tell me about ethics in data work."**
> Two decisions here. First, cutting the zone scoring rather than fabricating a mapping. Second, the framing: a headline said "lake levels fall to 49.73%" on a day the lakes were filling at their fastest rate of the season — the 49.73% was a year-on-year comparison, not a trend. Getting that right matters because the story shapes whether residents think conserving water helps. In this case it wouldn't have — the cut was a broken weir gate.

---

## The 90-second pitch

Lead with the finding. Method second. Recommendation last.

> Mumbai gets its water from seven lakes, and when supply gets cut it's reported as scarcity — the lakes are low. I pulled every BMC water cut I could document since 2016 and checked what was actually in the reservoirs on the day each was announced. Only one of eight happened at low storage. This July, BMC cut supply 20% across the city — and storage rose from 49% to 88% full over the same twelve days. That cut was a broken weir gate at Pise, not a drought, but the headline read "lake levels fall." So Mumbai's water risk has three causes — real scarcity, infrastructure failure, and precaution against a forecast — and they all reach residents as the same message. My recommendation is that BMC publish a cause code with every cut notice, because a shortage asks people to conserve and a broken pipe asks them to wait, and treating those identically spends public trust for nothing.

**Numbers to have on instant recall:** 7 lakes · 1,447,363 ML useful capacity · 8 cut events · 1 at low stock · 3 causes · 49.73% → 88.4% in 12 days · Bhatsa = 49.5% of capacity · 103 weekly CWC readings · 8/8 validation checks.

## If they push on scale

The honest framing: **this is a small dataset handled rigorously, not a big one handled loosely.** If they ask whether you can work at scale, the answer is that the pipeline is built to scale — discovery, caching, HEAD-filtered download, parse, validate, load — and it processed 499 PDFs to get there. The analysis is small because the *public record* is small, and you can prove you checked.

## What not to do

- Don't claim a multi-year daily dataset. You don't have one and the README says so.
- Don't present the cause classification as predictive.
- Don't defend the two `reported` event dates as verified. They're flagged; say so first.
- Don't lead with the pipeline. Lead with "only one of eight cuts happened at low storage."
