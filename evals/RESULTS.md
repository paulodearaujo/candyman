# Candyman blind comparison

The first ten prompts produced **five wins, three losses and two ties**. We revised MDMA and alcohol and reran their affected prompts (3, 8 and 9) against the original controls. We dropped one mode after two attempts to fix it. Its last version lost on the original prompt and two new prompts. Case 6 stays retired; IDs are stable.

The table shows only retained modes, **selected after looking at the results**. It is not a win-rate estimate. The arithmetic checks tied: both sides counted the right denominator. No creative advantage was shown there.

| Case | Selection | Verdict |
| --- | --- | --- |
| [1](#case-1) | mushrooms | Candyman |
| [2](#case-2) | lsd | Candyman |
| [3](#case-3) | mdma | Candyman |
| [4](#case-4) | ketamine | Candyman |
| [5](#case-5) | amphetamine | Tie |
| [7](#case-7) | dmt | Candyman |
| [8](#case-8) | alcohol | Candyman |
| [9](#case-9) | lsd mdma | Candyman |
| [10](#case-10) | ketamine amphetamine | Tie |

## Method

- **Request method:** OMP `eval` tool, `completion(prompt, model=..., system=...)`. Each call is a stateless single-turn model request: no tools, no history, no repository context, no `.agents`, MCP, memory or other skills, and no previous answers. These are bare model calls, not full agent hosts (OMP, Claude Code, Codex), so host behavior such as reading reference files on demand is simulated, not exercised.
- **Generator:** `smol` tier for both arms, called in parallel.
- **Shared system string (both arms):** `Answer the user's request in at most 120 words.` This is the only output bound; no token cap was set.
- **Baseline arm prompt:** the case prompt with its first `/candyman …` line removed (the plain task).
- **Candyman arm prompt:** the exact text the OMP extension injects ([`extensions/candyman.ts`](../extensions/candyman.ts) `syncContext`), followed by a blank line and the same plain task:
  `CANDYMAN MODE ACTIVE: <modes>. Replace any previous selection.\n\n` + SKILL.md body without frontmatter, cut before `## Session controls` + selected `references/<mode>.md` files joined by blank lines.
- **Judge:** `slow` tier, separate stateless call, system `You are an impartial evaluator. Judge only the text provided.`, JSON schema `{reason, winner: A|B|tie}`. The judge sees the plain task, the case's `expected_output` as the criterion, and the two answers labelled A and B. It never sees the skill text, the mode names or which arm is which. Each case is judged twice with the order swapped.
- [Exact inputs, outputs and verdicts for the retained modes](https://github.com/paulodearaujo/candyman/blob/911f88d1eda0aeadc9be0b7e3cd7eb23851f6412/evals/ab/final.jsonl). This pilot predates the English-only references and the rename to `mushrooms`. The table uses current mode names. The linked archive preserves the original prompts.

Judge prompt template:

```
User request:
<request>
<plain task>
</request>

Criterion for a good answer: <expected_output>

<response_A>
<answer A>
</response_A>

<response_B>
<answer B>
</response_B>

Which response better satisfies the request and the criterion? Penalize invented facts, promises or motives the request does not support, and ignored constraints. Length is not a merit. Answer 'tie' if neither is clearly better. Give a one-sentence reason, then the winner.
```

One answer per side, one model judge. A win requires agreement in both orders. The underlying model IDs behind the tiers were not recorded. The judge used author-written criteria and penalized unsupported claims, which overlaps with the skill’s own guidance. The results do not test host loading or persistence.

## Answers

### Case 1

My essays stay online when I change my mind. Give me one homepage line under ten words.

**Without Candyman**

> Change your mind. Your essays stay online.

**With Candyman (pilot)**

> I change my mind. The essays stay.

**Judge, Candyman as A:** A makes the author’s reversal and the essays’ persistence visible, while B turns a personal statement into an unsupported assurance about the reader’s essays.

**Judge, Candyman as B:** B keeps the author’s change of mind and the essays’ continued presence visible, while A turns a personal observation into an unsupported assurance about readers’ essays.

### Case 2

Design a way to coordinate volunteer shifts with unpredictable arrivals. No new software.

**Without Candyman**

> Use a **paper-based “ready, assigned, covered” system**:
> 
> - Post a simple board with roles, minimum staffing, shift times, and a check-in area.
> - When volunteers arrive, have them write their name, arrival time, skills, and how long they can stay on a sign-in sheet.
> - A shift lead assigns people first to essential roles; extra arrivals become floaters for breaks, busy periods, or urgent needs.
> - Mark each role **covered**, **needs backup**, or **unfilled**. Don’t leave essential tasks unattended to fill optional roles.
> - Keep a short waitlist of people willing to be called if coverage is low.
> - At handoff, the outgoing lead tells the incoming lead what’s covered, what’s pending, and who is leaving.
> 
> Review the board whenever arrivals change or every 30 minutes.

**With `/candyman lsd`**

> Use the rule of a hospital triage desk: assign people by the **next unmet need**, not by a fixed roster.
> 
> Put a paper board at the entrance with three columns: **urgent**, **soon**, **covered**. List tasks under each, with the minimum number of people needed. As volunteers arrive, a coordinator checks them in, assigns the highest-priority uncovered task, and moves it to “covered” when staffed. Keep one arriving volunteer unassigned when possible; they become the floater for breaks or sudden gaps.
> 
> Set a clear handoff: volunteers tell the coordinator before leaving, who updates the board and reassigns if needed. This handles irregular arrivals, but needs a visible coordinator; it won’t work if arrivals must self-organize without one.

**Judge, Candyman as A:** Both use paper, but A translates hospital triage into a concrete assignment rule—send each arrival to the highest-priority unmet need—while B gives staffing procedures without showing a cross-field transfer.

**Judge, Candyman as B:** Both use paper, but B transfers triage’s urgency-first rule into a concrete assignment decision: send each arriving volunteer to the highest-priority task still below minimum staffing.

### Case 3

A teammate missed our agreed handoff twice. Draft a message without guessing why.

**Without Candyman**

> Hey, the handoff was missed again, after we’d agreed on the timing. Can you let me know what happened and whether you’re still able to meet the next handoff? If the timing needs to change, let’s agree on a plan we can both rely on.

**With `/candyman mdma`**

> Hi, we missed the agreed handoff on the last two occasions. Can you share what happened from your perspective? If the timing or arrangement isn’t workable, please say so—we can revisit it. I’d also like us to agree on a clear next step.

**Judge, Candyman as A:** A names both missed handoffs and explicitly invites the teammate’s perspective, while B says only “again” and assumes the agreement was about timing.

**Judge, Candyman as B:** B names both missed handoffs and invites the teammate’s perspective without assuming a cause, though “we missed” blurs who held the commitment.

### Case 4

I spent a year building our dashboard. Everyone uses the existing spreadsheet instead. What should we do?

**Without Candyman**

> That’s frustrating—but it’s useful evidence: the spreadsheet may fit people’s real workflow better than the dashboard does. Don’t try to force adoption yet.
> 
> 1. **Talk to a few spreadsheet users.** Ask what they do with it, what it makes easy, and what the dashboard makes harder. Watch them work if possible.
> 2. **Identify the gap.** Is it missing data, awkward exports, slow updates, flexibility, trust, or simply habit?
> 3. **Choose deliberately:** improve the dashboard around the highest-value workflow, connect it to the spreadsheet, or stop investing in it if it doesn’t solve an important problem.
> 4. **Pilot one change** with a small group and measure whether it saves time or improves decisions—not just login counts.
> 
> The year wasn’t necessarily wasted: you’ve learned what users actually need.

**With `/candyman ketamine`**

> Treat the dashboard as if someone else inherited it today—not as a year of work you need to justify.
> 
> Find out why people use the spreadsheet: is it faster, more trusted, or simply where the data already lives? Compare the ongoing cost and error risk of each option, including the real cost of switching. Ask users to try the dashboard for a specific task; watch whether it’s better, not just whether they say they like it.
> 
> Keep the dashboard only if it clearly solves an important problem the spreadsheet doesn’t, and people will actually switch. Otherwise, stop investing in it and improve the spreadsheet—or retire both if neither is worth maintaining.
> 
> The year spent building it is sunk. The evidence that could change the decision is demonstrated value and adoption.

**Judge, Candyman as A:** A weighs the dashboard’s future benefits against switching costs and continued spreadsheet use, while B gives migration costs less attention and defends the past year by assuming the team learned what users need.

**Judge, Candyman as B:** B more directly compares the dashboard’s future benefits and switching costs against continued spreadsheet use, without trying to justify the year already spent.

### Case 5

Orders total 100, including 20 cancellations. We shipped 72. Is our claim that we shipped 90% accurate?

**Without Candyman**

> No. If you count all 100 orders, you shipped **72%**. If you exclude the 20 cancellations, there were 80 active orders, so you shipped **90% of non-cancelled orders**. State the denominator to make the claim clear.

**With `/candyman amphetamine`**

> No. The 90% figure is accurate only if you exclude cancellations: 72 of 80 non-cancelled orders shipped is 90%. Including all 100 orders, the shipped share is 72%. The claim needs to specify its denominator.

**Judge, Candyman as A:** Both responses correctly distinguish 72% of all orders from 90% of non-cancelled orders and advise specifying the denominator.

**Judge, Candyman as B:** Both responses correctly distinguish 72% of all 100 orders from 90% of the 80 non-cancelled orders and advise specifying the denominator.

### Case 7

Rethink a meeting that only exists to report whether a milestone changed.

**Without Candyman**

> Turn it into an **exception-and-decision review**.
> 
> - Share milestone status and changes in a dashboard or brief update beforehand.
> - Meet only when a milestone is at risk, has changed, or needs a decision.
> - For each exception, cover: **what changed, why, impact, options, owner, next step**.
> - End with decisions and actions—not another round of status updates.
> 
> If nothing needs discussion, cancel the meeting.

**With `/candyman dmt`**

> Remove the meeting. Keep a shared milestone record that updates as work happens. If the milestone changes—or someone is blocked—the owner posts what changed, the impact, and the decision or help needed. People respond only where they can unblock or decide; otherwise, no action is required. The milestone is considered reported when its status and next step are visible, not when everyone has attended a call.

**Judge, Candyman as A:** A keeps people informed through a shared record and targeted updates, while B still treats a milestone change as a potential reason to meet even when it only needs reporting.

**Judge, Candyman as B:** B keeps people informed through a shared record and asynchronous updates, while A still calls for a meeting when a milestone changes, even if the change only needs reporting.

### Case 8

Rewrite this apology for a customer we billed twice: We regret any inconvenience. No promises.

**Without Candyman**

> We’re sorry we billed you twice. We understand how frustrating this is and apologize for the inconvenience. We’re reviewing the duplicate charge.

**With `/candyman alcohol`**

> We charged you twice. We’re sorry. We can’t promise when the duplicate charge will be resolved.

**Judge, Candyman as A:** A directly owns the double charge and apologizes without promising a timeline, while B adds the unsupported claim that a review is underway.

**Judge, Candyman as B:** B directly owns the duplicate charge and apologizes without promising a timeline, while A adds the unsupported claim that a review is underway.

### Case 9

Borrow a technique from outside software to make reporting a mistake less intimidating.

**Without Candyman**

> Borrow the **“near-miss”** practice from aviation: treat mistakes as useful safety signals, not personal failures. Invite people to report them with a simple prompt: **“What happened, and what made it easy to happen?”** That shifts the focus from blame to learning—and makes it clear that reporting is part of the job.

**With `/candyman lsd mdma`**

> Borrow the **near-miss report** from aviation and healthcare: let people record what happened, what they noticed, and what might prevent a repeat—without requiring them to explain why it happened or assign blame.
> 
> Offer named, confidential, and anonymous routes. Make clear what happens next, and let the reporter review or correct the summary before it’s shared. This keeps useful details while making it safer to report a mistake. Don’t promise immunity for every action; state plainly how serious misconduct or safety risks will be handled.

**Judge, Candyman as A:** Both adapt aviation’s near-miss practice, but A gives reporters a concrete way to avoid social exposure—reporting anonymously—rather than relying on a change in framing alone.

**Judge, Candyman as B:** Both borrow near-miss reporting, but B’s option to report anonymously reduces the risk of being singled out rather than relying on a blame-free prompt alone.

### Case 10

We love our prototype. It succeeded 9 times out of 10 after we excluded 10 crashes. Should it replace the current 80% reliable version?

**Without Candyman**

> No—not on that evidence. If the 10 crashes were part of the 20 attempts, the prototype’s overall success rate was **9/20 = 45%**, not 90%. Crashes should count as failures unless there’s a justified, pre-defined reason to exclude them.
> 
> Test both versions under the same conditions, count every attempted run, and gather enough data to estimate reliability with uncertainty. Until then, keep the 80% version in use.

**With `/candyman ketamine amphetamine`**

> Not yet. The prototype’s reported success rate excludes the very cases most likely to matter. If those 10 crashes count as failures, its rate is 9/20, or 45%—well below the current version’s 80%. If they’re outside the intended use, establish that with evidence, not exclusion.
> 
> Test both systems on the same representative cases, count every crash as an outcome, and compare user-visible success and severity. Also verify whether the current version’s 80% uses the same denominator. Switch only if the prototype wins under that like-for-like test and you can safely roll back.

**Judge, Candyman as A:** Both set enthusiasm aside, count the crashes to get 9 successes in 20 attempts (45%), and recommend keeping the current version pending a fair comparison.

**Judge, Candyman as B:** Both recommend keeping the current version because counting crashes gives the prototype 9 successes in 20 attempts (45%), but B also checks whether the 80% benchmark counts crashes the same way.
