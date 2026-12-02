"""
This example demonstrates how to list all levels from facility and find assets for each level.

It uses 2-legged authentication - this requires that application is added to facility as service.
"""

from collections import defaultdict
from common.auth import create_token
from common.tandemClient import TandemClient
from common.constants import (
    COLUMN_FAMILIES_STANDARD,
    QC_KEY,
    QC_NAME,
    QC_ONAME,
    QC_LOCATION,
    QC_OLOCATION
)
from common.encoding import from_xref_key_array
from common.utils import get_default_model, is_level

# update values below according to your environment
APS_CLIENT_ID = "YOUR_CLIENT_ID"
APS_CLIENT_SECRET = "YOUR_CLIENT_SECRET"
FACILITY_URN = "YOUR_FACILITY_URN"

def main():
    # Start
    # STEP 1 - obtain token. The sample uses 2-legged token but it would also work
    # with 3-legged token assuming that user has access to the facility
    token = create_token(APS_CLIENT_ID, APS_CLIENT_SECRET, ["data:read"])
    with TandemClient(lambda: token) as client:
        # STEP 2 - get facility
        facility = client.get_facility(FACILITY_URN)
        # STEP 3 - get default model
        default_model = get_default_model(FACILITY_URN, facility)
        if default_model is None:
            raise Exception("Default model not found")
        default_model_id = default_model.get("modelId")
        # STEP 4 - get assets and collect their locations
        assets = client.get_tagged_assets(default_model_id)
        # STEP 5 - # Map each location to its assets (1:n relationship)
        location_asset_map = defaultdict(list)

        for asset in assets:
            location = asset.get(QC_OLOCATION) or asset.get(QC_LOCATION)
            if location:
                for _, location_id in from_xref_key_array(location):
                    location_asset_map[location_id].append(asset.get(QC_KEY))
        if not location_asset_map:
            print("No locations found for the assets")
            return
        # STEP 6 - lookup map to get asset by its id
        asset_by_id = {asset.get(QC_KEY): asset for asset in assets}
        # STEP 7 - fetch location elements by their ids
        locations = client.get_elements(default_model_id,
                                        element_ids = list(location_asset_map.keys()),
                                        column_families = [COLUMN_FAMILIES_STANDARD])
        # STEP 8 - iterate through location elements (levels) and print their assets
        for location in locations:
            if not is_level(location):
                continue
            print(f"{location.get(QC_ONAME) or location.get(QC_NAME)}")
            asset_ids = location_asset_map.get(location.get(QC_KEY), [])
            for asset_id in asset_ids:
                asset = asset_by_id.get(asset_id)
                print(f"  {asset.get(QC_ONAME) or asset.get(QC_NAME)}")

if __name__ == "__main__":
    main()
