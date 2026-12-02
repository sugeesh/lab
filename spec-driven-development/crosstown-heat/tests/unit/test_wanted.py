from crosstownheat import config
from crosstownheat.systems.wanted import WantedLevel


def test_heat_values_and_star_thresholds():
    w = WantedLevel()
    w.report_crime("ped_shot")
    assert (w.heat, w.stars) == (1.0, 1)
    w.report_crime("police_hit")
    assert (w.heat, w.stars) == (3.0, 2)
    w.report_crime("officer_shot")
    assert (w.heat, w.stars) == (6.0, 3)
    for kind in ("ped_runover", "vehicle_destroyed", "theft_seen", "ped_shot"):
        w.report_crime(kind)
    assert (w.heat, w.stars) == (10.0, 4)
    w.report_crime("officer_shot")
    assert w.stars == 4


def test_any_crime_gives_at_least_one_star():
    w = WantedLevel()
    w.report_crime("theft_seen")
    assert w.stars == 1


def test_decay_when_unseen():
    w = WantedLevel()
    for _ in range(10):
        w.report_crime("ped_shot")
    assert w.stars == 4
    ticks = 0
    while w.stars > 0 and ticks < 100000:
        w.update(config.DT, seen=False)
        ticks += 1
    assert abs(ticks / 60 - 4 * 15) < 0.5   # one star per 15 s
    w.report_crime("ped_shot")
    w.update(14.0, seen=False)
    w.update(5.0, seen=True)      # being seen resets the timer
    assert w.stars == 1


def test_decay_resets_heat_to_threshold():
    w = WantedLevel()
    for _ in range(7):
        w.report_crime("ped_shot")
    assert w.stars == 3
    w.update(15.0, seen=False)
    assert w.stars == 2 and w.heat == config.STAR_THRESHOLDS[1]


def test_quota():
    w = WantedLevel()
    assert [config.POLICE_QUOTA[i] for i in range(5)] == [0, 1, 2, 3, 4]
    assert w.quota() == 0
