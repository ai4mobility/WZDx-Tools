import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', '..')

os.environ['WZDX_SNAPSHOT'] = os.path.join(
    ROOT, 'snapshots', '2026-11-05'
)
os.environ['WZDX_NOW'] = '1793888460'  # Thu Nov 5 2026 09:21 EST

sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)

import tools as M


# Records used as cases
BUSCH_CLOSURE = '4577091647/292055206'  # East Busch Blvd, right lane of 3 closed
BUSCH_PARENT  = '4577091647'            # Parent: impact unknown, no lanes
STALE_FL      = '2861177735'            # US-221, very old
AZ_NO_SIGNAL  = '267686'                # AZ US-60: verification False + accuracy null


# ---- Expected values ----

GC = 0.45  # Green-to-cycle ratio for the capacity test

EXP_BUSCH_LANES   = '2 of 3 travel lane(s) open'
EXP_BUSCH_PERLANE = '855'
EXP_BUSCH_GROUP   = '1,710'

EXP_BUSCH_LABEL = 'HIGH'
EXP_STALE_LABEL = 'LOW'
EXP_AZ_LABEL    = 'MEDIUM'


def test_capacity_saturation_flow():
    # Rule: s*N*(g/C) on an arterial, shoulders excluded
    out = M.estimate_capacity('FL', BUSCH_CLOSURE, GC)

    assert EXP_BUSCH_LANES in out, out
    assert EXP_BUSCH_PERLANE in out and EXP_BUSCH_GROUP in out, out


def test_capacity_requires_valid_gc():
    # Rule: g/C required; feed has no signal timing
    assert (
        'must be a number between 0 and 1'
        in M.estimate_capacity('FL', BUSCH_CLOSURE, 0)
    )


def test_capacity_no_lane_detail():
    # Rule: no lanes -> cannot estimate
    assert (
        'cannot be estimated'
        in M.estimate_capacity('FL', BUSCH_PARENT, GC)
    )


def test_confidence_high():
    # Rule: HIGH when fresh + verified + complete
    assert (
        f'Confidence: {EXP_BUSCH_LABEL}'
        in M.rate_confidence('FL', BUSCH_CLOSURE)
    )


def test_confidence_low_stale():
    # Rule: LOW when stale with no support
    assert (
        f'Confidence: {EXP_STALE_LABEL}'
        in M.rate_confidence('FL', STALE_FL)
    )


def test_confidence_arizona_no_signal():
    # Rule: AZ verification treated as no signal
    out = M.rate_confidence('AZ', AZ_NO_SIGNAL)

    assert 'feed supplies no date verification' in out, out
    assert f'Confidence: {EXP_AZ_LABEL}' in out, out


def test_completeness_separate_from_confidence():
    # Rule: completeness shown separately from confidence
    out = M.rate_confidence('FL', BUSCH_PARENT)

    assert 'Completeness:' in out and 'NOT reported' in out, out


def test_plain_vs_rate_confidence():
    plain = M.rate_confidence_plain('FL', BUSCH_CLOSURE)
    mine = M.rate_confidence('FL', BUSCH_CLOSURE)

    assert 'Confidence:' not in plain and 'is_start_date_verified=' in plain, plain
    assert 'Confidence:' in mine, mine


def test_plain_vs_estimate_capacity():
    plain = M.estimate_capacity_plain('FL', BUSCH_CLOSURE, GC)
    mine = M.estimate_capacity('FL', BUSCH_CLOSURE, GC)

    assert plain.strip().isdigit(), plain
    assert 'Method:' in mine and 'Screening estimate only' in mine, mine


if __name__ == '__main__':
    tests = [
        (n, f)
        for n, f in list(globals().items())
        if n.startswith('test_') and callable(f)
    ]

    bad = 0

    for n, f in tests:
        try:
            f()
            print('PASS', n)

        except Exception as e:
            bad += 1
            print(
                'FAIL',
                n,
                '\n    ',
                type(e).__name__,
                str(e)[:300]
            )

    print(f'{len(tests) - bad} of {len(tests)} pass')

    sys.exit(1 if bad else 0)