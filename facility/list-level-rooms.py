"""
This example demonstrates how to list all levels from facility and related rooms.

It uses 2-legged authentication - this requires that application is added to facility as service.
"""

from collections import defaultdict

from common.auth import create_token
from common.tandemClient import TandemClient
from common.constants import (
    COLUMN_FAMILIES_STANDARD,
    COLUMN_FAMILIES_REFS,
    QC_KEY,
    QC_NAME,
    QC_ONAME,
    QC_PARENT
)
from common.utils import get_default_model, is_level, is_room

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
        # STEP 4 - get all elements from the default model
        elements = client.get_elements(default_model_id, column_families=[ COLUMN_FAMILIES_STANDARD, COLUMN_FAMILIES_REFS])
        # STEP 5 - create map between rooms and their levels
        level_room_map = defaultdict(list)

        for element in elements:
            if not is_room(element):
                continue
            level_ref = element.get(QC_PARENT)
            if level_ref is None:
                continue
            # STEP 6 - store index of room in map
            level_room_map[level_ref].append(element.get(QC_KEY))
        # STEP 6 - build room lookup map
        room_by_id = {element.get(QC_KEY): element for element in elements if is_room(element)}
        # STEP 7 - iterate through levels and print names of related rooms
        # we reuse elements which we already got from server and skip elements which aren't of type level
        for element in elements:
            if not is_level(element):
                continue
            room_ids = level_room_map.get(element.get(QC_KEY))
            if room_ids is None:
                continue
            print(f"{element.get(QC_ONAME) or element.get(QC_NAME)}")
            # STEP 8 - iterate through related rooms and print their names
            for room_id in room_ids:
                room = room_by_id.get(room_id)
                print(f"  {room.get(QC_ONAME) or room.get(QC_NAME)}")


if __name__ == "__main__":
    main()
