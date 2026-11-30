# Channel audit: @TheWhatIfClubTV, 2026-11-28

Source: public pull `research/channel-audit/public/` (16 uploads, 2026-11-16 to 2026-11-27, 8 subscribers, about 5,100 views). No Studio data yet. Impressions, click rate, swipe-away rate and retention are all unknown, so every cause below is inferred from views.

## What happened
- **Shorts:** the median fell from 308 views (Nov 16-21, 9 Shorts) to 77 (Nov 22-27, 5 Shorts).
- **Peaks:** "What if you could hear everything?" (886) and "What if you forgot nothing?" (826).
- **Long videos:** the shark got 13 views and the $2 lottery video got 1.
- This is a 12-day-old channel that never passed YouTube's first test on a small group of viewers, rather than an established channel that collapsed.

## Causes, most likely first
1. **No lane.** The topics ran across ants, Dettol, a GTA VI clip, a door story, the moon, memory, guns, the deep sea, a chameleon, sleep, a shark, the lottery and the em dash. The channel was also renamed "Lever Theory" (scams, money, engineering) while the handle stayed WhatIfClub. YouTube has no consistent audience to show the next upload to.
2. **Long-form at 8 subscribers.** Long videos rely on the homepage and suggested videos, which a new channel barely gets. Shorts viewers rarely follow over to long videos.
3. **Packaging hid the subject.**
   - The lottery title "Your Two-Dollar Ticket vs the Math Behind the Sign" and its thumbnail "$1.5 BILLION ON PURPOSE." never say lottery, Powerball or jackpot. A viewer said they couldn't tell what it was about.
   - The pipeline's own title, "Why Did Powerball Make Its Jackpot Harder to Win?", was clearer, but it was replaced by hand at upload.
   - The flashlight Short's "THE DEEP SAW YOU" has the same problem.
4. **Pattern to test, unproven:** both peaks give *you* a new sense or ability and use one bold image.
5. **Possible minor causes:** reach-limiting topics (a child swallowing Dettol, a game-footage clip) and 3 uploads on one day.

The niche is not the cause. The radar on 2026-11-28 labels Science what-ifs as Rising, with small channels making 70% of the top recent hits.

## Rules adopted (user decision: What-if Shorts + long-form expansions)
- **Lane:** `config/channel.yaml` `lane:`, checked by `scripts/check_lane.py` when a video is started.
- **Long-form:** only to expand a Short whose views beat the channel's Short median, using `studio channel-stats` for fresh numbers. An override needs a written reason, which is logged.
- **Packaging:** the title and the thumbnail text must name the subject (`scripts/check_packaging.py`, which the package stage must pass). A title changed by hand is checked in the app's Package section before posting.
- **Warnings:**
  - a Short title that doesn't address "you";
  - reach-risk topics.

## Still needed to confirm
- For each Short, "Viewed vs swiped away".
- For the two long videos, impressions and click-through rate.
- Which tool made the two peak Shorts.

## Update 2026-11-29: first YouTube Analytics pull (owner data)
Data is about 2 days behind: 14 videos; the four newest uploads (including "never blinked") are not in it. "Engaged share" = engagedViews / views, used as a stand-in for Studio's "viewed vs swiped away".

- **Traffic:** Shorts feed 3,621 of about 4,085 views (89%), search 216.
- **Engaged share goes with views:** top 5 Shorts average 49%, the other 7 (50+ views, 70 s or less) 35%. "Hear everything" 56%, "forgot nothing" 57%; "gun on the Moon" 25%, "awake 72 hours" 14% (only 44 views).
- **The main leak is early:** across 12 Shorts the average retention curve goes 115% at 5% of the video, 101% at 10%, 86% at 15%, 77% at 20% (above 100% = replays). On a 55 s Short that is the fall between about second 3 and second 11.
- **Few reach the end:** the average curve ends at 22%; top-5 Shorts 13%.
- **Subscribers:** 4 gained across these videos; 1 share.
- **Not available from the API:** impressions and click-through rate.
- **Limits:** 12 Shorts and small counts. Videos shown to more people also get colder viewers, so lower late retention on winners does not show that their content was worse.
