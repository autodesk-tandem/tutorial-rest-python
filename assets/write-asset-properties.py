"""
This example demonstrates how to update properties of an asset.

It uses 2-legged authentication - this requires that application is added to facility as service.
"""

from common.auth import create_token
from common.tandemClient import TandemClient
from common.constants import (
    COLUMN_FAMILIES_DTPROPERTIES,
    MUTATE_ACTIONS_INSERT,
    QC_KEY,
    QC_NAME,
    QC_ONAME
)

# update values below according to your environment
APS_CLIENT_ID = 'YOUR_CLIENT_ID'
APS_CLIENT_SECRET = 'YOUR_CLIENT_SECRET'
FACILITY_URN = 'YOUR_FACILITY_URN'
ASSET_ID_PROPERTY = 'Device ID'

ASSET_VALUES = {
    "AHU001" : {
        "Flow Rate": 2300, # number
        "Function": ["Ventilation"], # tags
        "Status": "AVAILABLE" # string
    }
}

def main():
    # Start
    # STEP 1 - obtain token to authenticate subsequent API calls
    token = create_token(APS_CLIENT_ID, APS_CLIENT_SECRET, ['data:read', 'data:write'])
    with TandemClient(lambda: token) as client:
        # STEP 2 - get facility
        facility = client.get_facility(FACILITY_URN)
        # STEP 3 - iterate through facility models
        default_model = get_default_model(FACILITY_URN, facility)
        if default_model is None:
            raise Exception("Default model not found")
        model_id = default_model.get("modelId")
        schema = client.get_model_schema(model_id)
        # STEP 4 - create map between name and property definition
        property_map = {
            attr["name"]: attr
            for attr in schema["attributes"]
            if attr.get("fam") == COLUMN_FAMILIES_DTPROPERTIES
        }
        prop_def = property_map.get(ASSET_ID_PROPERTY, None)
        if prop_def is None:
            raise Exception(f"Unable to locate property: {ASSET_ID_PROPERTY}")
        # STEP 5 - iterate through assets and collect changes
        assets = client.get_tagged_assets(model_id)
        keys = []
        mutations = []

        for asset in assets:
            asset_tag = asset.get(prop_def.get("id"), None)
            if asset_tag is None:
                continue
            props = ASSET_VALUES.get(asset_tag, None)
            if props is None:
                continue
            print(f"Asset tag: {asset_tag} ({asset.get(QC_ONAME) or asset.get(QC_NAME)})")
            for prop_name, prop_value in props.items():
                prop = property_map.get(prop_name, None)
                if prop is None:
                    continue
                print(f"  {prop_name}:{prop_value}")
                keys.append(asset.get(QC_KEY))
                mutations.append([
                    MUTATE_ACTIONS_INSERT,
                    prop.get("fam"),
                    prop.get("col"),
                    prop_value
                ])
        if len(keys) == 0:
            return
        client.mutate_elements(model_id, keys, mutations, "Update asset properties")
        print(f"Updated properties: {len(mutations)}")


if __name__ == "__main__":
    main()
