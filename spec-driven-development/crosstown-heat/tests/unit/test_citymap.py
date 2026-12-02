import pytest

from crosstownheat.world.citymap import CityMap, MapError, TileKind


@pytest.fixture(scope="module")
def city():
    return CityMap.load_default()


def test_dimensions(city):
    assert (city.width, city.height) == (160, 160)
    assert city.tile == 64


def test_boundary_ring_is_water_or_wall(city):
    for i in range(160):
        for x, y in ((i, 0), (i, 159), (0, i), (159, i)):
            assert city.kind(x, y) in (TileKind.WATER, TileKind.WALL)


def test_validate_passes_and_has_respawns(city):
    city.validate(expected=160)
    assert len(city.respawn_points) >= 5
    for p in city.respawn_points:
        assert city.tile_at(p.x, p.y) is TileKind.SIDEWALK


def test_solidity_rules(city):
    assert city.solid_for_vehicle(0, 0)        # water
    assert city.stops_bullet(0, 10)            # wall
    assert not city.stops_bullet(10, 0)        # water does not stop bullets
    roads = [(x, y) for y in range(160) for x in range(160) if city.is_road(x, y)]
    x, y = roads[0]
    assert not city.solid_for_vehicle(x, y)
    assert not city.solid_for_person(x, y)


def test_bad_maps_rejected():
    with pytest.raises(MapError):
        CityMap(["~~~", "~.", "~~~"])
    bad = ["~~~~~", "~.~.~", "~~~~~"]
    with pytest.raises(MapError):
        CityMap(bad).validate()   # roads not connected
