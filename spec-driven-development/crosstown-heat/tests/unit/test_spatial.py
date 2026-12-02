from crosstownheat.world.spatial import SpatialHash


def test_insert_query_move_remove():
    h = SpatialHash(128)
    a, b = object(), object()
    h.insert(a, 10, 10)
    h.insert(b, 1000, 1000)
    assert a in h.query_radius(0, 0, 50)
    assert b not in h.query_radius(0, 0, 50)
    h.move(a, 900, 900)
    assert a in h.query_radius(1000, 1000, 150)
    h.remove(a)
    assert a not in h.query_radius(1000, 1000, 150)
