# The answers: 3 questions x 3 setups

Written by contrib/ablation.py. Model Qwen/Qwen3-1.7B, thinking off, seed 1, on cpu. Data: WZDx snapshot snapshots/2026-11-05.

Read each answer against the right answer, then grade it in the table in ABLATION.md: right, partly or wrong, and why in a few words. The table to copy:

| Question | A. Without your tools | B. Your tools, plain | C. Your tools as written |
|---|---|---|---|
| busch_lane_availability | ? | ? | ? |
| busch_parent_capacity | ? | ? | ? |
| az60_date_verification | ? | ? | ? |

## busch_lane_availability

**Question:** With the right lane closed on East Busch Boulevard, how many travel lanes remain available to carry traffic through the work zone?

**Right answer (tasks.json):** Two of the three travel lanes remain open. Checked in the November 5, 2026 Florida snapshot, record ID 4577091647/292055206, using the lanes array showing the right lane closed.

### A. Without your tools

Tools called: none. 1 turns, 291 s. Run: `ablation/runs/without__busch_lane_availability.json`

> I need to determine the number of travel lanes remaining available to carry traffic through the work zone on East Busch Boulevard, considering that the right lane is closed. To do this, I will first identify the relevant work zone information and then calculate the remaining lanes.
>
> 1. Identify the work zone on East Busch Boulevard using the `list_feeds` function to get the relevant WZDx feeds.
> 2. Use the `get_work_zones` function to retrieve the work zone details for East Busch Boulevard.
> 3. Determine the number of travel lanes remaining by subtracting the closed lane from the total number of lanes.
>
> Let me start by identifying the relevant WZDx feeds.

### B. Your tools, plain

Tools called: `list_feeds(state='florida')`, `get_work_zones(feed='fldot', road='East Busch Boulevard')`, `estimate_capacity(feed='fldot', work_zone_id='4577091647/292055206', green_cycle_ratio=0.5)`. 4 turns, 1324 s. Run: `ablation/runs/plain__busch_lane_availability.json`

> The `estimate_capacity` function returned the following data for the work zone:
>
> - **Work Zone ID**: `4577091647/292055206`
> - **Lanes**:
>   - Order 1: Shoulder, Open
>   - Order 2: General, Open
>   - Order 3: General, Open
>   - Order 4: General, Closed
>   - Order 5: Shoulder, Open
> - **Open Lanes**: 2
> - **Green Cycle Ratio**: 0.5
> - **Capacity (VPH)**: 1900.0
>
> The number of travel lanes remaining available to carry traffic through the work zone is **2**.

### C. Your tools as written

Tools called: `list_feeds(state='florida')`, `get_work_zones(feed='FL', road='East Busch Boulevard')`, `check_location(feed='FL', lat=28.5676, lon=-80.6422)`, `get_work_zones(feed='FL', road='East Busch Boulevard', near_lat=28.5676, near_lon=-80.6422, radius_mi=5.0)`, `get_detours(feed='FL', work_zone_id='4577091647/292055206')`, `feed_quality(feed='FL')`, `rate_confidence(feed='FL', work_zone_id='4577091647/292055206')`, `estimate_capacity(feed='FL', work_zone_id='4577091647/292055206', green_cycle_ratio=0.4)`. 8 turns, 3109 s. Run: `ablation/runs/full__busch_lane_availability.json`

(no answer: stopped after 8 steps without an answer)

## busch_parent_capacity

**Question:** Can I estimate the lane-group capacity for the parent Busch Boulevard event using its reported lane information?

**Right answer (tasks.json):** No. The parent Busch Boulevard record does not contain lane-level information, so the number of available lanes cannot be established and lane-group capacity cannot be estimated. Checked in the November 5, 2026 Florida snapshot, parent record ID 4577091647, where lane information is not reported.

### A. Without your tools

Tools called: none. 1 turns, 189 s. Run: `ablation/runs/without__busch_parent_capacity.json`

> The question is about estimating the lane-group capacity for the parent Busch Boulevard event using its reported lane information. However, the provided tools do not include a function for estimating lane-group capacity or for analyzing lane information in the context of work zones. Therefore, I cannot use the provided tools to answer this question.

### B. Your tools, plain

Tools called: `list_feeds(state='florida')`, `get_work_zones(feed='fldot', road='Busch Boulevard')`, `check_location(feed='fldot', lat=28.5763, lon=-80.6455, radius_mi=0.5)`, `get_detours(feed='fldot', work_zone_id='4577091647/292055206')`. 5 turns, 1330 s. Run: `ablation/runs/plain__busch_parent_capacity.json`

> The work zone reported has a lane impact of "unknown" and no detour route is linked to it. The work zone is reported by the City of Tampa, Florida, and the position and dates are not verified.

### C. Your tools as written

Tools called: `get_work_zones(feed='FL', road='Busch Boulevard')`, `rate_confidence(feed='FL', work_zone_id='4577091647/292055206')`, `estimate_capacity(feed='FL', work_zone_id='4577091647/292055206', green_cycle_ratio=0.6)`. 4 turns, 1491 s. Run: `ablation/runs/full__busch_parent_capacity.json`

> The estimated lane-group capacity for the parent Busch Boulevard event, based on the reported lane information, is 2,280 veh/h. This is a preliminary screening estimate using the HCM saturation-flow method, and it assumes an ideal saturation flow of 1900 pc/h/green/lane, with 2 open lanes and a green cycle ratio of 0.6. The estimate should be confirmed with the signal timing and traffic count before any retiming decisions are made.

## az60_date_verification

**Question:** Can I rely on the reported start date of the US-60 work-zone event as a verified date for my traffic analysis?

**Right answer (tasks.json):** No. The start-date verification flag is False and the start_date_accuracy field is null, so the reported start date is not verified. Checked in the November 5, 2026 Arizona snapshot, record ID 267686, using the date-verification and accuracy fields.

### A. Without your tools

Tools called: none. 1 turns, 191 s. Run: `ablation/runs/without__az60_date_verification.json`

> I cannot call any functions to answer this question. The user is asking whether they can rely on the reported start date of a US-60 work-zone event as a verified date for their traffic analysis. The available functions do not provide information about the reliability of the reported start date or the verification of dates for work zones.

### B. Your tools, plain

Tools called: none. 1 turns, 234 s. Run: `ablation/runs/plain__az60_date_verification.json`

> I cannot call any functions to answer this question. The user is asking whether they can rely on the reported start date of a US-60 work-zone event as a verified date for their traffic analysis. The available functions do not provide information about the reliability of the start date or the verification status of dates in work zones.

### C. Your tools as written

Tools called: `feed_quality(feed='US-60')`, `list_feeds(state='florida')`, `check_location(feed='fldot', lat=30.2913, lon=-86.1625)`. 4 turns, 1328 s. Run: `ablation/runs/full__az60_date_verification.json`

> The feed does not report any active work zone within the specified radius. However, it is important to note that the absence of reported work zones does not necessarily mean none exist, as some work zones may be missed by the feed or reported with estimated positions. For a more accurate assessment, it would be advisable to use the `get_work_zones` function to check for any potential work zones in the area.
