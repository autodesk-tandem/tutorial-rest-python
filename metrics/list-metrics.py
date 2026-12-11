"""
This example demonstrates how to get metrics from given facility and print their latest values.
    
It uses 2-legged authentication - this requires that application is added to facility as service.
"""

from collections import defaultdict
from datetime import datetime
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
        # STEP 3 - get metrics from stream configurations
        stream_configs = client.get_stream_configs(default_model.get("modelId"))
        metrics = [c for c in stream_configs if c.get("streamSettings", {}).get("calculationSettings", None)]
        # STEP 4 - map elements to metrics. Each metric has link to source element so we can track which metrics belong to which elements
        # The source element is stored in the "elem" field of the source identifiers
        source_metric_map = defaultdict(set)

        for metric in metrics:
            for calculation in metric.get("streamSettings", {}).get("calculationSettings", {}).values():
                for variable in calculation.get("vars", {}).values():
                    for source in variable.get("sourceIdentifiers", []):
                        elem = source.get("elem")
                        if not elem:
                            continue
                        source_metric_map[elem].add(metric.get("elementId"))
        # STEP 5 - get elements
        element_ids = list(source_metric_map.keys())

        if len(element_ids) == 0:
            raise Exception("No elements found for the metrics")
        elements = client.get_elements(default_model.get("modelId"), element_ids)
        # STEP 6 - get last readings for metrics
        metric_settings = {m.get("elementId"): m.get("streamSettings") for m in metrics}
        last_readings = client.get_stream_last_reading(default_model.get("modelId"), list(metric_settings.keys()))
        
        for element in elements:
            print(f"Element: {element.get(QC_ONAME) or element.get(QC_NAME)} ({element.get(QC_KEY)})")
            # Get the full key for the element to match with source_metric_map
            element_key = to_full_key(element.get(QC_KEY), is_logical_element(element.get(QC_ELEMENT_FLAGS)))
            metric_ids = source_metric_map.get(element_key, [])

            for metric_id in metric_ids:
                settings = metric_settings.get(metric_id, None)
                if not settings:
                    print(f"    Metric ({metric_id}) has no settings")
                    continue
                last_reading = last_readings.get(metric_id, None)
                if not last_reading:
                    print(f"    Metric ({metric_id}) has no last reading")
                    continue
                print(f"    Metric: {settings.get('metricGroup', {}).get('name')}")
                values = last_reading.get(settings.get("metricGroup", {}).get("attrID"))
                if not values:
                    print(f"    Metric has no value for the configured attribute")
                    continue
                for ts, value in values.items():
                    print(f"      {datetime.fromtimestamp(int(ts)/1000).isoformat()}: {value}")


if __name__ == "__main__":
    main()
