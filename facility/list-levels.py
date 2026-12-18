"""
This example demonstrates how to list all levels from facility.

It uses 2-legged authentication - this requires that application is added to facility as service.
"""

from common.auth import create_token
from common.tandemClient import TandemClient
from common.constants import (
    QC_ELEVATION,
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
    # STEP 1 - obtain token. The sample uses 2-legged token but it would also work
    # with 3-legged token assuming that user has access to the facility
    token = create_token(APS_CLIENT_ID, APS_CLIENT_SECRET, ['data:read'])
    with TandemClient(lambda: token) as client:
        # STEP 2 - get facility
        facility = client.get_facility(FACILITY_URN)
        # STEP 3 - get default model
        default_model = get_default_model(FACILITY_URN, facility)
        
        if not default_model:
            raise Exception("Default model not found")
        # STEP 3 - iterate through levels and print their name and elevation
        levels = client.get_levels(default_model.get('modelId'))
        for level in levels:
            # STEP 4 - read elevation
            elevation = level.get(QC_ELEVATION, 0.0)
            # STEP 5 - print out level name and elevation
            print(f'{level.get(QC_ONAME) or level.get(QC_NAME)}:{elevation}')


if __name__ == '__main__':
    main()
