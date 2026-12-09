"""
This example demonstrates how to get configured states for streams in the facility.
    
It uses 2-legged authentication - this requires that application is added to facility as service.
"""

from collections import defaultdict
from common.auth import create_token
from common.tandemClient import TandemClient
from common.constants import QC_ELEMENT_FLAGS, QC_KEY, QC_NAME, QC_ONAME
from common.encoding import to_full_key
from common.utils import get_default_model, is_logical_element

# update values below according to your environment
APS_CLIENT_ID = "YOUR_CLIENT_ID"
APS_CLIENT_SECRET = "YOUR_CLIENT_SECRET"
FACILITY_URN = "YOUR_FACILITY_URN"

def main():
    # STEP 1 - obtain token. The sample uses 2-legged token but it would also work with 3-legged token
    # assuming that user has access to the facility
    token = create_token(APS_CLIENT_ID, APS_CLIENT_SECRET, ["data:read"])
    with TandemClient(lambda: token) as client:
        # STEP 2 - get facility and default model. The default model has same id as facility
        facility = client.get_facility(FACILITY_URN)
        default_model = get_default_model(FACILITY_URN, facility)
        if not default_model:
            raise Exception("Default model doesn't exist")
        default_model_id = default_model.get("modelId")
        # STEP 3 - read stream configurations
        stream_configs = client.get_stream_configs(default_model_id)
        # STEP 4 - build map between stream and its states. Each stream can have multiple states applied.
        stream_state_map = defaultdict(list)

        for stream_config in stream_configs:
            state_settings = stream_config.get("streamSettings", {}).get("stateSettings", {})

            for attr_id, states in state_settings.items():
                for state_id, state_setting in states.items():
                    state = {
                        **state_setting,
                        "state": state_id,
                        "attrID": attr_id
                    }
                    # STEP 5 - build mapping from stream to its states. Note stream can have 0 to n states applied.
                    stream_state_map[stream_config.get("elementId")].append(state)
        # STEP 6 - get stream elements
        stream_ids = list(stream_state_map.keys())

        if len(stream_ids) == 0:
            print("No configured stream states found")
            return
        streams = client.get_elements(default_model_id, stream_ids)
        # STEP 7 - get model schema and build lookup map
        schema = client.get_model_schema(default_model_id)
        attribute_map = {attr["id"]: attr for attr in schema.get("attributes", [])}
        for stream in streams:
            # Get the full key for the element to match with stream_state_map
            stream_key = to_full_key(stream.get(QC_KEY), is_logical_element(stream.get(QC_ELEMENT_FLAGS)))
            print(f"Stream: {stream.get(QC_ONAME) or stream.get(QC_NAME)} ({stream_key})")
            states = stream_state_map.get(stream_key, [])
            for state in states:
                print(f"  State: {state.get('name')} ({state.get('state')})")
                print(f"    Parameter: {attribute_map.get(state.get('attrID'), {}).get('name', state.get('attrID'))}")

if __name__ == "__main__":
    main()
