"""discover_places with a tighter text-query set (UCF lesson: 'apartments'/'condominiums' text search burned budget)."""
import sys; sys.path.insert(0, "/Users/elijahwangchen/FML_rebuild/aggregator")
import discover_places as D
D.BUDGET = 16.0
D.TEXT_Q = ["student apartments", "apartment complex", "condominium complex"]
D.main("florida")
