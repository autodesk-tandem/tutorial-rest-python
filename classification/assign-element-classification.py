"""
This example demonstrates how to create assets for BIM elements and apply classification to them.
The scenario is quite simple - there is hardcoded mapping between element name
and classification. It can be used as a reference sample in case that more
advanced logic is needed.

It uses 2-legged authentication - this requires that application is added to facility as service.
"""

from common.auth import create_token
from common.tandemClient import TandemClient
from common.constants import (
    COLUMN_FAMILIES_STANDARD,
    COLUMN_FAMILIES_XREFS,
    COLUMN_NAMES_OCLASSIFICATION,
    MUTATE_ACTIONS_INSERT,
    QC_HOST_OF_ASSET,
    QC_KEY,
    QC_NAME,
    QC_ONAME
)
from common.utils import get_default_model

# update values below according to your environment
APS_CLIENT_ID = 'YOUR_CLIENT_ID'
APS_CLIENT_SECRET = 'YOUR_CLIENT_SECRET'
FACILITY_URN = 'YOUR_FACILITY_URN'

def main():
    # Start
    # STEP 1 - obtain token to authenticate subsequent API calls
    token = create_token(APS_CLIENT_ID, APS_CLIENT_SECRET, ["data:read", "data:write"])
    with TandemClient(lambda: token) as client:
        # STEP 2 - get facility & facility template
        facility = client.get_facility(FACILITY_URN)
        facility_template = client.get_facility_template(FACILITY_URN)
        # this defines mapping between element name and classification
        element_class_map = {
            "Door - Interior - Double" : "Interior Doors",
            "Door - Interior - Single" : "Interior Doors",
            "Door - Exterior - Double" : "Exterior Doors",
            "Door - Exterior - Single" : "Exterior Doors"
        }
        # STEP 3 - build map between element name and classification id
        class_map = {}
        for name in element_class_map.keys():
            class_name = element_class_map[name]
            # find classification data for the given name - each row has id and name
            class_data = next((c for c in facility_template["classification"]["rows"] if c[1] == class_name), None)
            if class_data is None:
                print(f"Classification '{class_name}' not found in facility template")
                continue
            # store mapping between element name and classification id
            class_map[name] = class_data[0]
        # STEP 4 - get default model for the facility
        default_model = get_default_model(FACILITY_URN, facility)
        if default_model is None:
            raise Exception("Default model not found")
        # STEP 5 - iterate through facility models and create assets based on mapping
        asset_class_map = {}

        for link in facility.get("links"):
            model_id = link.get("modelId")
            # STEP 6 - skip default model - this is where assets are stored
            if model_id == default_model.get("modelId"):
                continue
            # STEP 7 - iterate through elements in the model and prepare classification list
            print(f"Processing model: {link.get('label')}")
            elements = client.get_elements(model_id, column_families=[COLUMN_FAMILIES_STANDARD, COLUMN_FAMILIES_XREFS])
            element_class_list = []

            for element in elements:
                # STEP 8 - check if there is associated asset and skip if present
                asset_id = element.get(QC_HOST_OF_ASSET, None)
                if asset_id is not None:
                    continue
                element_name = element.get(QC_ONAME) or element.get(QC_NAME)
                if element_name not in class_map:
                    continue
                class_id = class_map[element_name]
                element_id = element.get(QC_KEY)
                element_class_list.append({
                    "element_id": element_id,
                    "class_id": class_id
                })
            if len(element_class_list) == 0:
                continue
            # STEP 9 - create assets for collected BIM elements
            element_ids = [e["element_id"] for e in element_class_list]
            result = client.make_assets(model_id, element_ids, "Create assets")
            # order of asset ids corresponds to order of input ids. There is 1:1 mapping
            # between element_ids and returned keys
            for i, asset_id in enumerate(result["keys"]):
                asset_class_map[asset_id] = element_class_list[i]["class_id"]
            print(f"  Created assets: {len(result['keys'])}")
        # STEP 10 - apply classification to created assets
        asset_ids = []
        mutations = []

        for asset_id, class_id in asset_class_map.items():
            asset_ids.append(asset_id)
            mutations.append([
                MUTATE_ACTIONS_INSERT,
                COLUMN_FAMILIES_STANDARD,
                COLUMN_NAMES_OCLASSIFICATION,
                class_id
            ])
       
        if len(asset_ids) == 0:
            return
        client.mutate_elements(default_model.get("modelId"), asset_ids, mutations, 'Apply classification')
        print(f"Applied classification: {len(asset_ids)}")


if __name__ == "__main__":
    main()
