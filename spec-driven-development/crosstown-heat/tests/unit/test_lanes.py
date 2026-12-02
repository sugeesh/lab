import pytest

from crosstownheat.world.citymap import CityMap
from crosstownheat.world.lanes import RoadGraph


@pytest.fixture(scope="module")
def graph():
    return RoadGraph(CityMap.load_default())


def test_every_junction_is_road_and_connected(graph):
    city = graph.city
    assert len(graph.nodes) == 100
    for x, y in graph.node_tiles:
        for dx in range(2):
            for dy in range(2):
                assert city.is_road(x + dx, y + dy)
    for i in range(len(graph.nodes)):
        assert graph.bfs_path(0, i), f"junction {i} unreachable"


def test_edges_cover_all_street_tiles(graph):
    city = graph.city
    t = city.tile
    covered = set()
    for a, b in graph.edges:
        pa, pb = graph.nodes[a], graph.nodes[b]
        steps = int(pa.distance_to(pb) // (t / 2))
        for i in range(steps + 1):
            p = pa + (pb - pa) * (i / steps)
            for off in (-32, 32):
                q = p + ((pb - pa).normalize().rotate(90) * off)
                covered.add(city.to_tile(q.x, q.y))
    streets = {(x, y) for y in range(city.height) for x in range(city.width) if city.char(x, y) == "."}
    assert streets <= covered


def test_lanes_are_on_the_right(graph):
    a, b = graph.edges[0]
    start, end, d = graph.lane_points(a, b)
    back_start, _, _ = graph.lane_points(b, a)
    # two directions of the same street use different lanes
    assert start.distance_to(back_start) > 40
    assert graph.city.is_road(*graph.city.to_tile(start.x + d.x * 100, start.y + d.y * 100))


def test_shortest_crossing_is_long(graph):
    nw = graph.nearest_node(graph.nodes[0])
    se = graph.nearest_node(graph.nodes[-1])
    path = graph.bfs_path(nw, se)
    length = sum(graph.nodes[path[i]].distance_to(graph.nodes[path[i + 1]]) for i in range(len(path) - 1))
    assert length >= 45 * 1024   # >= 45 streets: ~2 minutes corner to corner even flat out (FR-002)
