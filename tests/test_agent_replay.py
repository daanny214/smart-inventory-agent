import pytest

from agent.replay import replay
from data_center.generate import main
from sources import DataCenterSource


@pytest.fixture(scope="module")
def scores(tmp_path_factory):
    folder = tmp_path_factory.mktemp("shop")
    main(["--end", "2026-12-17", "--days", "200", "--out", str(folder)])
    return replay(DataCenterSource(folder), folder / "truth", days=45)


def test_scores_both_policies(scores):
    assert list(scores.index) == ["owner", "agent"]
    assert (scores.sold_out_days.between(0, 1)).all()


def test_the_agent_loses_fewer_sales_than_the_owner(scores):
    assert scores.loc["agent", "lost_naira"] < scores.loc["owner", "lost_naira"]
    assert scores.loc["agent", "sold_out_days"] < scores.loc["owner", "sold_out_days"]
