# Knowledge card: rate_confidence and estimate_capacity

This card records the decision rules used by the arterial-capacity estimator (`estimate_capacity`) and the WZDx
record-confidence tool (`rate_confidence`). Each implemented rule is tied to a regression test so that changes to
the code can be checked against the stated behavior. Who the tools are for, and why they are designed this way,
is in DESIGN.md.

## Rules

| # | Rule: what a transportation engineer knows | Source | Where in tools.py | Test |
|---|---|---|---|---|
| 1 | Arterial capacity is estimated as c = s × N × (g/C), shoulders excluded: use an ideal base saturation flow s = 1,900 pc/h/ln, count only explicitly reported open travel lanes in the same movement lane group, multiply by the user-supplied g/C, and report per-lane and lane-group capacity as a screening estimate, not a full HCM operational analysis. | HCM 6th ed. (TRB, 2016), signalized-intersection methods; FHWA Traffic Signal Timing Manual §3.3 (c = s(g/C)); FHWA Signalized Intersections Informational Guide (ideal 1,900 veh/h baseline and assumptions). | `estimate_capacity`, `_lane_counts`, `S_BASE` | `test_capacity_saturation_flow` |
| 2 | A valid g/C value is required; the feed does not provide the signal timing needed to compute it. Require a numeric 0 < g/C ≤ 1 and do not silently supply a default; the user obtains effective green and cycle length from an intersection timing sheet or signal-controller data. | WZDx WorkZoneRoadEvent and Device Feed schemas carry work-zone, lane, and temporary-signal-mode data but not the effective green time or cycle length needed for a movement's g/C. | `estimate_capacity` (g/C validation) | `test_capacity_requires_valid_gc` |
| 3 | If lane-level detail is absent, capacity cannot be estimated. Do not infer open travel lanes from the parent record, route description, or shoulders; return a clear "cannot be estimated" message when the lane array has no usable travel lanes. | snapshots/2026-11-05: lane detail is reported for only 2% of active Florida records and 12% of active Arizona records. WZDx defines `lanes` as optional in WorkZoneRoadEvent. | `_lane_counts`, `estimate_capacity` | `test_capacity_no_lane_detail` |
| 4 | HIGH confidence requires a fresh (≤7 days), positively date-verified (where the feed supplies a usable signal), sufficiently complete record, with no conflicting low worker-confidence value; missing worker-confidence is not itself a negative signal. | The Busch Boulevard closure record in snapshots/2026-11-05, together with the project's confidence mapping. This is a project rule, not a scale prescribed by WZDx. | `_trust_signals`, `_label`, `rate_confidence` | `test_confidence_high` |
| 5 | LOW means stale (>30 days) with no supporting verified-date or worker-confidence signal, or explicitly low worker confidence combined with explicitly unverified dates; missing lane/impact data alone does not make a record LOW. | snapshots/2026-11-05: the Florida feed has a long stale tail (441 records months old, 10 over one year, max update age 912 days). The 30-day boundary is the project's configurable operating threshold. | `_trust_signals`, `_label` | `test_confidence_low_stale` |
| 6 | Arizona's all-False date-verification pattern is treated as no positive verification signal, not proof the dates are wrong: it is False for every active record with null accuracy, so it does not discriminate. Report that the feed supplies no date verification and rely on freshness and other indicators rather than auto-lowering every Arizona record. | snapshots/2026-11-05: Arizona verification flags are 100% False and date-accuracy values are null. WZDx WorkZoneRoadEvent defines the verification flags as whether a start/end has been confirmed. | `_trust_signals` (date_signal), `rate_confidence` | `test_confidence_arizona_no_signal` |
| 7 | Completeness is not the same as accuracy or trustworthiness. Show whether impact, lane, and worker-presence information is reported as a separate completeness note; distinguish a missing field (NOT reported) from a present field whose value is explicitly "unknown"; missingness alone does not force LOW but can prevent a record from qualifying as HIGH. | WZDx gives distinct meanings to the date-verification flags, `vehicle_impact`, `lanes`, and worker-presence fields; they describe different aspects of a record and are not interchangeable. | `_trust_signals` (complete), `rate_confidence` | `test_completeness_separate_from_confidence` |

## Capacity estimation rule

The capacity tool is for arterial signalized-intersection screening. For a lane group with N explicitly reported
open travel lanes it calculates capacity_per_lane = 1,900 × (g/C) and lane_group_capacity = 1,900 × N × (g/C).
The ideal base saturation-flow value is 1,900 passenger cars per hour per lane. FHWA's public guide attributes
that default to HCM; this toolkit adopts 1,900 as its fixed ideal baseline for a screening calculation rather than
claiming a measured or locally calibrated value. It is used without adjustment factors because the snapshot does
not consistently provide lane width, heavy-vehicle percentage, grade, parking/curb interference, or turning-movement
composition. Shoulders are excluded from N, and the counted travel lanes are assumed to belong to the same movement
lane group and share the supplied g/C. The result is an ideal passenger-car-based screening estimate, not a
field-calibrated estimate of actual mixed-traffic throughput. The g/C value must be supplied by the user; zero,
non-numeric, or values above 1 are invalid. The result identifies its method and states that it is a screening
estimate only.

## Confidence rating rule

Record age is measured from the snapshot's update_date against the configured snapshot time, in three freshness
buckets: fresh (0-7 days), aging (8-30 days), and stale (more than 30 days). Date verification is a positive trust
signal only when the feed actually supplies a positive verification value: False means not confirmed; null means
the field supplies no value; neither is proof the recorded date is factually wrong.

- HIGH: fresh, positively date-verified where supported by the feed, sufficiently complete in impact/lane reporting, and no conflicting low worker-confidence signal.
- MEDIUM: some usable support exists but one or more HIGH conditions are missing, for example an 8-30-day-old record, estimated/unverified dates, incomplete lane/impact reporting, or an Arizona record where date verification does not distinguish records but freshness or another trust indicator is available.
- LOW: stale (more than 30 days) with no supporting verified-date or worker-confidence signal, or explicitly low worker confidence combined with explicitly unverified dates.
- UNKNOWN: no usable update timestamp, no positive date-verification signal, and no worker-confidence signal from which to rate the record.

The position-verification flag is not used because it does not vary in the active Florida or Arizona records.
Date-accuracy fields are not scored separately when they duplicate the Boolean verification flags, which WZDx now
prefers over the deprecated accuracy fields. Source organization is retained for traceability, not assigned an
unvalidated reliability score.

## Completeness and interpretation

The confidence label summarizes the available evidence about record reliability. The completeness note separately
reports whether operational fields such as lane detail, vehicle impact, and worker presence are present. A record
may be trustworthy but incomplete, or complete but not independently verified. The tool preserves that distinction
and does not invent missing values.

## Plain vs. yours

The `_plain` functions expose the underlying raw result: `estimate_capacity_plain` returns a bare capacity number,
and `rate_confidence_plain` returns the record's raw verification fields. The served tools add the project's
interpretation: `estimate_capacity` adds the capacity method, the open/total lane counts, and the screening
limitations, while `rate_confidence` adds a HIGH/MEDIUM/LOW/UNKNOWN label with reasons plus a separate completeness
note. `test_plain_vs_estimate_capacity` and `test_plain_vs_rate_confidence` check that the plain versions carry none
of this and the served versions do.

## What the data cannot tell

The WZDx snapshot does not provide the signal's effective green time or cycle length, so it cannot supply g/C;
obtain those from the intersection signal-timing sheet or controller records. It does not provide a reliable truck
percentage for the approach; obtain that from a classified field count. Feed records alone cannot confirm current
field conditions such as the actual lane configuration, queue length, lane utilization, temporary obstructions,
grade, or whether workers and traffic-control devices are present; confirm those with a site visit and field counts.
Do not infer any of these from a missing WZDx field. For the capacity calculation, also confirm that the open lanes
being counted belong to the same signal movement/lane group and share the supplied g/C, or the simple multiplication
by lane count is not appropriate.

## Freshness thresholds and confidence interpretation

The tool uses update-age buckets of 0-7 days (fresh), 8-30 days (aging), and more than 30 days (stale). The 7-day
boundary is grounded in the Florida snapshot's median update age of 7 days; the snapshot also has a long tail of
records months old, including 10 more than one year old. The Arizona snapshot has a median update age of 0 days but
includes records as old as 463 days. The 30-day boundary is an initial operational cutoff separating moderately aged
records from the stale tail; it is configurable and should be reassessed when the feeds or monitoring requirements
change. For Arizona, the date-verification flag is consistently False and the accuracy field is null; because the
feed gives the same value for every active record, it provides no positive signal that can distinguish one record
from another. This is treated as no positive date-verification signal, not as proof that every date is wrong and not
as a reason to assign every Arizona record LOW confidence.

## AI use

AI (Claude, Opus 4.8) wrote the Python from my rules: `tools.py` (both tools, their `_plain` baselines, and
`RAW_RESULTS`), the `server.py` wiring with a first-draft instructions string, and the `test_tools.py` test code.
I chose the task, the person who asks, the two tools, every rule and its source, the g/C value, and all expected
test values, which I found and checked against the raw records in `snapshots/2026-11-05`. I wrote this card and the
four sections of DESIGN.md. AI also pointed me to the HCM, FHWA, and WZDx sources, which I verified before citing.

## Sources

1. Transportation Research Board / National Academies, Highway Capacity Manual, Sixth Edition: A Guide for Multimodal Mobility Analysis (2016): https://www.nationalacademies.org/publications/24798.
2. Federal Highway Administration, Traffic Signal Timing Manual, Chapter 3, §3.3 "Capacity and Critical Movement Analysis": https://ops.fhwa.dot.gov/publications/fhwahop08024/chapter3.htm. Documents the signalized-movement relationship c = s(g/C) and the commonly assumed ideal saturation flow of 1,900 passenger cars per hour per lane.
3. Federal Highway Administration, Signalized Intersections: Informational Guide: https://highways.dot.gov/sites/fhwa.dot.gov/files/2022-06/fhwasa13027.pdf. Its saturation-flow discussion describes the ideal-rate assumptions and why observed/prevailing flow can differ.
4. USDOT Work Zone Data Exchange, WorkZoneRoadEvent object documentation: https://github.com/usdot-jpo-ode/wzdx/blob/develop/spec-content/objects/WorkZoneRoadEvent.md.
5. USDOT Work Zone Data Exchange, v4.2 Device Feed schema: https://github.com/usdot-jpo-ode/wzdx/blob/develop/schemas/4.2/DeviceFeed.json.
6. Project data: snapshots/2026-11-05 (Florida and Arizona active-record distributions and the named Busch, stale Florida, and Arizona test records).
7. Project tests: test_capacity_saturation_flow, test_capacity_requires_valid_gc, test_capacity_no_lane_detail, test_confidence_high, test_confidence_low_stale, test_confidence_arizona_no_signal, test_completeness_separate_from_confidence.

Scope note: The 1,900 value is an ideal baseline used by this project's screening estimator. It is not a measured
saturation flow for Busch Boulevard and does not mean prevailing conditions have been adjusted. A full HCM analysis
requires site- and movement-specific inputs.
