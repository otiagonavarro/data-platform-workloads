import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "dags"))

from common.landing import table_name_for  # type: ignore


def test_table_name_for_topic():
    assert table_name_for("crm.sales.opportunity.v1") == "crm_events__sales_opportunity_v1"
    assert table_name_for("crm.marketing.campaign_member.v1") == "crm_events__marketing_campaign_member_v1"
