#!/usr/bin/env python3
"""publish_buildings plan must skip a merged building instead of aborting the campus."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import publish_buildings as P  # noqa: E402


class Boom:
    def __init__(self, exc):
        self.exc = exc

    def call(self, name, args):
        raise self.exc


class Ok:
    def call(self, name, args):
        assert name == "get_building"
        assert args["id"] == 6748
        return {"profile": {"floorPlans": {}}, "building": {"name": "Fox Chase"}}


def test_merged_building_is_skipped_with_the_site_message():
    msg = "get_building returned an error: building 6746 was merged into 6748"
    prof, why = P.fetch_profile(Boom(RuntimeError(msg)), "fiu", 6746)
    assert prof is None
    assert why == msg and "6748" in why


def test_a_non_merge_error_still_raises():
    msg = "get_building returned an error: The housing service is unavailable. Please try again."
    try:
        P.fetch_profile(Boom(RuntimeError(msg)), "fiu", 6573)
    except RuntimeError as e:
        assert "unavailable" in str(e)
    else:
        raise AssertionError("a service blip must still stop the plan")


def test_a_live_profile_is_returned():
    prof, why = P.fetch_profile(Ok(), "fiu", 6748)
    assert why is None
    assert prof["building"]["name"] == "Fox Chase"


def test_plan_loop_records_the_merge_and_keeps_going():
    """The plan walk skips the merged id and still reads the next building."""
    calls = []

    class Mix:
        def call(self, name, args):
            calls.append(args["id"])
            if args["id"] == 6746:
                raise RuntimeError("get_building returned an error: building 6746 was merged into 6748")
            return {"profile": {"floorPlans": {}}, "building": {"name": "kept"}}

    notes = []
    for oid, bid in (("fox-chase-condominium-1", 6746), ("fox-chase-condominium-2", 6748)):
        g, merged = P.fetch_profile(Mix(), "fiu", bid)
        if merged:
            notes.append(f"- skipped, merged building: {oid} (id {bid}): {merged[:300]}")
            continue
        notes.append(f"read {oid}")
    assert calls == [6746, 6748]
    assert notes[0].startswith("- skipped, merged building: fox-chase-condominium-1")
    assert "merged into 6748" in notes[0]
    assert notes[1] == "read fox-chase-condominium-2"


if __name__ == "__main__":
    failed = 0
    tests = [v for k, v in list(globals().items()) if k.startswith("test_")]
    for t in tests:
        try:
            t()
            print("ok", t.__name__)
        except Exception as e:  # noqa: BLE001
            failed += 1
            print("FAIL", t.__name__, repr(e))
    print(f"{len(tests) - failed}/{len(tests)} passed")
    sys.exit(1 if failed else 0)
