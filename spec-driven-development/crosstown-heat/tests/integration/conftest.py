import pytest

from crosstownheat.session import GameSession


@pytest.fixture
def session():
    return GameSession(seed=3)


@pytest.fixture
def empty_session():
    return GameSession(seed=3, populate=False)
