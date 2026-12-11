"""Two work-zone tools for a traffic engineer deciding whether to retime a signal, change a DMS, or ignore a
reported work zone:

  * rate_confidence      how trustworthy one reported work-zone record is (a label + reasons), kept separate from
                         how complete it is (whether lane/impact were reported)
  * estimate_capacity    a preliminary HCM saturation-flow estimate of a signalized arterial approach's
                         through-capacity under the reported lane closure

Each tool has a *_plain baseline (not served to the model) for the ablation, and a RAW_RESULTS entry.
The toolkit (wzdx_tools.py, imported as T) does the plumbing: loading feeds, times, lanes, units.
Rules, sources and tests are in KNOWLEDGE.md (the student's work).
"""
import os, sys, json
from typing import Optional
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
import wzdx_tools as T


# ---------------------------------------------------------------- shared
def _find_record(F, work_zone_id):
    wid = str(work_zone_id)
    for f in F['wz']:
        if str(f.get('id')) == wid:
            return f
    return None


def _age_days(p, now):
    """Days since the record was last updated (core_details.update_date). None if there is no usable timestamp."""
    u = T._ts((p.get('core_details') or {}).get('update_date'))
    return None if not u else (now - u).days


# ================================================================ TOOL 1: rate_confidence
def _trust_signals(p, now):
    """The documented fields the confidence label is built from. Position verification is excluded: it does not
    vary (false for every record in both feeds on the Nov 5 snapshot)."""
    isv_s, isv_e = p.get('is_start_date_verified'), p.get('is_end_date_verified')
    # Three states: True = verified, False = explicitly unverified, no-signal = the feed does not really supply
    # verification. Arizona sends is_*_date_verified=False on 100% of records with *_accuracy=null, so that False is
    # a feed default, not a judgment: a real signal is detected by the presence of accuracy (FL: 'verified'/
    # 'estimated'; AZ: null) or an explicit True. (KNOWLEDGE.md)
    date_signal = (isv_s is True or isv_e is True
                   or p.get('start_date_accuracy') is not None or p.get('end_date_accuracy') is not None)
    dates_verified = date_signal and isv_s is True and isv_e is True
    dates_unverified_explicit = date_signal and isv_s is False and isv_e is False
    wp = p.get('worker_presence') or {}
    worker_reported = bool(wp.get('confidence'))
    wc = (wp.get('confidence') or '').lower()
    age = _age_days(p, now)
    impact_reported = (p.get('vehicle_impact') or 'unknown') not in ('unknown', '', None)
    lanes_reported = bool(p.get('lanes'))
    return {
        'age': age,
        'fresh': age is not None and age <= 7,
        'moderate': age is not None and 8 <= age <= 30,
        'stale': age is not None and age > 30,
        'has_date_info': date_signal,
        'dates_verified': dates_verified,
        'dates_unverified_explicit': dates_unverified_explicit,
        'worker_reported': worker_reported,
        'worker_high': wc == 'high',
        'worker_low': wc == 'low',
        'impact_reported': impact_reported,
        'lanes_reported': lanes_reported,
        'complete': impact_reported or lanes_reported,
    }


def _label(s):
    """The student's mapping (KNOWLEDGE.md). Checked UNKNOWN, then HIGH, then LOW, else MEDIUM."""
    # UNKNOWN: no usable timestamp, no date-verification signal, no worker-confidence info. Lane/impact alone is not enough.
    if s['age'] is None and not s['has_date_info'] and not s['worker_reported']:
        return 'unknown'
    # HIGH
    if s['has_date_info']:
        high = s['fresh'] and s['dates_verified'] and (not s['worker_reported'] or s['worker_high']) and s['complete']
    else:                                                             # no verification signal (Arizona)
        high = s['fresh'] and s['worker_high'] and s['impact_reported'] and s['lanes_reported']
    if high:
        return 'high'
    # LOW
    if (s['stale'] and not s['dates_verified'] and not s['worker_high']) or (s['worker_low'] and s['dates_unverified_explicit']):
        return 'low'
    return 'medium'


def _reasons(s):
    r = []
    if s['age'] is None:
        r.append('no update timestamp')
    else:
        band = 'fresh' if s['fresh'] else 'moderately aged' if s['moderate'] else 'stale'
        r.append(f"updated {s['age']} day(s) ago ({band})")
    if not s['has_date_info']:
        r.append('feed supplies no date verification (treated as unknown, not held against it)')
    elif s['dates_verified']:
        r.append('start and end dates verified')
    elif s['dates_unverified_explicit']:
        r.append('dates explicitly not verified')
    else:
        r.append('dates estimated, not fully verified')
    if s['worker_reported']:
        r.append('workers reported, confidence ' + ('high' if s['worker_high'] else 'low' if s['worker_low'] else 'moderate'))
    else:
        r.append('no worker-presence report')
    return r


@T._errors_as_text
def rate_confidence(feed: str, work_zone_id: str) -> str:
    """How much to trust ONE reported work-zone record before acting on it (for example before retiming a signal).
    feed: 'FL', 'AZ' or a name from list_feeds. work_zone_id: the id shown by get_work_zones or check_location.
    Returns a confidence label (high, medium, low, or unknown) with the reasons, built only from documented WZDx
    fields: date verification (where the feed truly supplies it), record freshness (days since update_date; fresh
    <=7, moderate 8-30, stale >30), and worker-presence confidence. Position verification is not used because it
    does not vary in these feeds. A feed that reports no real verification (Arizona) is treated as unknown, not as
    evidence of unreliability. The label describes trustworthiness only; whether lane impact was reported is shown
    separately as a data-completeness note, so missing information is not mistaken for inaccurate information.
    Freshness thresholds are operational (based on the Nov 5 feed) and may be refined. This reads a reported,
    self-declared record: it is not independent verification, and a closure acted on in the field should be
    confirmed with the reporting agency. For feed-wide quality use feed_quality; for an unknown id call
    get_work_zones or check_location first. Read-only."""
    F = T._load(feed); now = T._now()
    f = _find_record(F, work_zone_id)
    if f is None:
        return (f"Error: no work zone with id '{work_zone_id}' in the {F['name']} feed. Call get_work_zones or "
                f"check_location to get a valid id.")
    p = f['properties']; cd = p.get('core_details', {})
    s = _trust_signals(p, now)
    label = _label(s)
    org = T._orgs(F['info']).get(cd.get('data_source_id'), cd.get('data_source_id'))
    road = ', '.join(cd.get('road_names') or []) or 'road not named'
    complete = ('lane impact reported' if s['complete']
                else 'lane impact NOT reported (a completeness limit, not an accuracy problem)')
    lines = [f"Confidence: {label.upper()} for work zone {work_zone_id} on {road} ({F['name']} feed, reported by {org}).",
             'Why: ' + '; '.join(_reasons(s)) + '.',
             'Completeness: ' + complete + '.',
             'This is a reported record, not independently verified; confirm with the agency before acting in the field.']
    return '\n'.join(lines)


def rate_confidence_plain(feed: str, work_zone_id: str) -> str:
    """Baseline: the record's trust-related fields as the feed gives them, with no label and no synthesis."""
    F = T._load(feed)
    f = _find_record(F, work_zone_id)
    if f is None:
        return f'no record with id {work_zone_id}'
    p = f['properties']; cd = p.get('core_details', {})
    return (f"id={work_zone_id} is_start_date_verified={p.get('is_start_date_verified')} "
            f"is_end_date_verified={p.get('is_end_date_verified')} update_date={cd.get('update_date')} "
            f"worker_presence={p.get('worker_presence')} vehicle_impact={p.get('vehicle_impact')} lanes={bool(p.get('lanes'))}")


# ================================================================ TOOL 2: estimate_capacity
S_BASE = 1900          # HCM ideal saturation flow, pc/h/green/lane (base only; no adjustment factors applied)


def _lane_counts(p):
    """Open and total TRAVEL lanes in the reported lane group (shoulders excluded). None if no lane detail."""
    lanes = p.get('lanes')
    if not lanes:
        return None
    travel = [l for l in lanes if 'shoulder' not in (l.get('type') or '')]
    if not travel:
        return None
    n_open = sum(1 for l in travel if l.get('status') != 'closed')
    return {'total': len(travel), 'open': n_open, 'closed': len(travel) - n_open}


@T._errors_as_text
def estimate_capacity(feed: str, work_zone_id: str, green_cycle_ratio: float, demand_vph: Optional[float] = None) -> str:
    """Preliminary screening estimate of the through-capacity of a signalized ARTERIAL approach under a reported
    lane closure, by the HCM saturation-flow method c = s * N * (g/C). feed: 'FL', 'AZ' or a name from list_feeds.
    work_zone_id: the id from get_work_zones or check_location. green_cycle_ratio (g/C): the effective-green-to-
    cycle ratio for the approach, between 0 and 1; it is REQUIRED because the WZDx feed does not carry signal
    timing, and no default is assumed. demand_vph: optional approach demand (veh/h); given it, the tool also
    reports the volume-to-capacity ratio. Returns capacity per open lane and for the whole lane group, in veh/h,
    with N = open travel lanes (shoulders excluded, closed lanes removed). Uses the HCM ideal saturation flow
    s = 1900 pc/h/green/lane, base only: no heavy-vehicle, lane-width, grade or turning adjustment factors, because
    the feed does not supply them. This is a screening estimate for a signalized arterial, not a full HCM
    operational analysis, and not valid for freeways (freeway work-zone capacity uses a different method). If the
    record reports no lane detail, capacity cannot be estimated and the tool says so. A signal-timing engineer
    should confirm the real timing and a traffic count before retiming. Read-only."""
    if not isinstance(green_cycle_ratio, (int, float)) or not (0 < green_cycle_ratio <= 1):
        return f"Error: green_cycle_ratio (g/C) must be a number between 0 and 1. Received {green_cycle_ratio!r}."
    F = T._load(feed)
    f = _find_record(F, work_zone_id)
    if f is None:
        return (f"Error: no work zone with id '{work_zone_id}' in the {F['name']} feed. Call get_work_zones or "
                f"check_location to get a valid id.")
    p = f['properties']; cd = p.get('core_details', {})
    road = ', '.join(cd.get('road_names') or []) or 'road not named'
    lc = _lane_counts(p)
    if lc is None:
        return (f"Work zone {work_zone_id} on {road} reports no lane detail, so the number of open travel lanes is "
                f"unknown and capacity cannot be estimated from this feed. Lane counts would have to come from a "
                f"field observation or the permit.")
    if lc['open'] == 0:
        return (f"Work zone {work_zone_id} on {road}: all {lc['total']} travel lane(s) are reported closed, so the "
                f"approach through-capacity is 0 veh/h while the closure is in effect.")
    per_lane = S_BASE * green_cycle_ratio
    group = per_lane * lc['open']
    lines = [f"Preliminary capacity estimate for work zone {work_zone_id} on {road} ({F['name']} feed): a signalized "
             f"arterial approach with {lc['open']} of {lc['total']} travel lane(s) open ({lc['closed']} closed).",
             f"Method: HCM saturation flow, c = s * N * (g/C), with s = {S_BASE} pc/h/green/lane (ideal, base only), "
             f"N = {lc['open']} open lane(s), g/C = {green_cycle_ratio:g}.",
             f"- capacity per open lane: {per_lane:,.0f} veh/h",
             f"- lane-group capacity (N = {lc['open']}): {group:,.0f} veh/h"]
    if demand_vph is not None:
        vc = demand_vph / group
        lines.append(f"- v/c at demand {demand_vph:g} veh/h: {vc:.2f}"
                     + ('  (demand exceeds capacity; oversaturated)' if vc > 1 else ''))
    lines.append("Screening estimate only, not a full HCM operational analysis: s is the ideal value with no "
                 "adjustment factors (heavy vehicles, lane width, grade, turns), g/C is user-supplied, and the lane "
                 "configuration is reported, not verified. Confirm signal timing and a traffic count before retiming.")
    return '\n'.join(lines)


def estimate_capacity_plain(feed: str, work_zone_id: str, green_cycle_ratio: float, demand_vph: Optional[float] = None) -> str:
    """Baseline: open-lane count times a flat 1900 * g/C, no method, no assumptions, no limits."""
    F = T._load(feed)
    f = _find_record(F, work_zone_id)
    if f is None:
        return f'no record with id {work_zone_id}'
    lc = _lane_counts(f['properties'])
    if lc is None:
        return 'no lanes'
    return f"{S_BASE * green_cycle_ratio * lc['open']:.0f}"


# ================================================================ registration + ablation
TOOLS = [rate_confidence, estimate_capacity]
READ_ONLY = {'rate_confidence', 'estimate_capacity'}

# ablation 'plain' setup: the same tools with the transportation knowledge removed from what the model reads
PLAIN_DESCRIPTIONS = {
    'rate_confidence': 'Return a confidence value for a work-zone record. feed: feed name. work_zone_id: the '
                       'record id. Read-only.',
    'estimate_capacity': 'Compute a capacity number for a work-zone record. feed: feed name. work_zone_id: the '
                         'record id. green_cycle_ratio: a number. demand_vph: an optional number. Read-only.',
}


@T._errors_as_text
def rate_confidence_raw(feed: str, work_zone_id: str) -> str:
    """The same inputs as rate_confidence, returned raw: the record's trust fields as JSON, no label."""
    F = T._load(feed)
    f = _find_record(F, work_zone_id)
    if f is None:
        return json.dumps({'error': f'no record with id {work_zone_id}'})
    p = f['properties']; cd = p.get('core_details', {})
    return json.dumps({'id': work_zone_id, 'is_start_date_verified': p.get('is_start_date_verified'),
                       'is_end_date_verified': p.get('is_end_date_verified'), 'update_date': cd.get('update_date'),
                       'worker_presence': p.get('worker_presence'), 'vehicle_impact': p.get('vehicle_impact'),
                       'lanes': p.get('lanes')}, default=str)


@T._errors_as_text
def estimate_capacity_raw(feed: str, work_zone_id: str, green_cycle_ratio: float, demand_vph: Optional[float] = None) -> str:
    """The same inputs as estimate_capacity, returned raw: the lanes and a bare capacity number as JSON."""
    F = T._load(feed)
    f = _find_record(F, work_zone_id)
    if f is None:
        return json.dumps({'error': f'no record with id {work_zone_id}'})
    p = f['properties']; lc = _lane_counts(p)
    cap = None if lc is None else S_BASE * green_cycle_ratio * lc['open']
    return json.dumps({'id': work_zone_id, 'lanes': p.get('lanes'), 'open_lanes': (lc or {}).get('open'),
                       'green_cycle_ratio': green_cycle_ratio, 'demand_vph': demand_vph, 'capacity_vph': cap},
                      default=str)


RAW_RESULTS = {'rate_confidence': rate_confidence_raw, 'estimate_capacity': estimate_capacity_raw}

if __name__ == '__main__':
    os.environ.setdefault('WZDX_SNAPSHOT', os.path.join(os.path.dirname(__file__), '..', '..', 'snapshots', '2026-11-05'))
    os.environ.setdefault('WZDX_NOW', '1793888460')
    print(rate_confidence('FL', '4577091647/292055206'))              # Busch Blvd closure
    print('---')
    print(estimate_capacity('FL', '4577091647/292055206', 0.45, demand_vph=1200))
