"""Custom ZHA quirk: Tuya TS0601 dimmer _TZE284_nqqylykc (nieuwe firmware).

Gebaseerd op TuyaSingleSwitchDimmerGPWithED00 uit zha-quirks, met:
- fabrikantcode _TZE284_nqqylykc
- extra datapunt 5 (maximale helderheid) als attribuut `maximum_level`
  (0xEF03) op het Level-cluster, naast de bestaande `minimum_level`
  (0xEF01, DP 3) en `bulb_type` (0xEF02, DP 4).

Waarden voor minimum_level/maximum_level: schaal 0-255 (wordt omgerekend
naar de Tuya-schaal 0-1000).

Helderheid (DP 2) is geschaald: 100% in HA = DP_MAX (zie hieronder) op de
dimmer, zodat het hele HA-bereik zichtbaar dimt.
"""

import copy
from typing import Final

import zigpy.types as t
from zigpy.zcl.foundation import ZCLAttributeDef

from zhaquirks.const import ENDPOINTS, INPUT_CLUSTERS, MODELS_INFO
from zhaquirks.tuya.mcu import (
    DPToAttributeMapping,
    TuyaLevelControl,
    TuyaLevelControlManufCluster,
)
from zhaquirks.tuya.ts0601_dimmer import (
    TuyaInWallLevelControlNM,
    TuyaSingleSwitchDimmerGPWithED00,
)


class TuyaInWallLevelControlMaxNM(TuyaInWallLevelControlNM):
    """Level cluster met extra attribuut voor maximale helderheid."""

    class AttributeDefs(TuyaInWallLevelControlNM.AttributeDefs):
        """Attribute definitions."""

        maximum_level: Final = ZCLAttributeDef(
            id=0xEF03, type=t.uint32_t, is_manufacturer_specific=True
        )


# Bovengrens van het dimbereik op de Tuya-schaal (0-1000).
# 100% in Home Assistant = DP_MAX op de dimmer. Boven ~80% wordt de lamp
# niet feller, dus 800. Aanpassen = dit getal wijzigen + HA herstarten.
DP_MAX = 800


class TuyaLevelControlManufClusterMax(TuyaLevelControlManufCluster):
    """Tuya MCU cluster met DP 5 = maximale helderheid en geschaald DP 2."""

    dp_to_attribute = {
        **TuyaLevelControlManufCluster.dp_to_attribute,
        2: DPToAttributeMapping(
            TuyaLevelControl.ep_attribute,
            "current_level",
            converter=lambda x: min(255, (x * 255) // DP_MAX),
            dp_converter=lambda x: (x * DP_MAX) // 255,
        ),
        5: DPToAttributeMapping(
            TuyaLevelControl.ep_attribute,
            "maximum_level",
            converter=lambda x: (x * 255) // 1000,
            dp_converter=lambda x: (x * 1000) // 255,
        ),
    }

    data_point_handlers = {
        **TuyaLevelControlManufCluster.data_point_handlers,
        5: "_dp_2_attr_update",
    }


class TuyaSingleSwitchDimmerGP_TZE284(TuyaSingleSwitchDimmerGPWithED00):
    """TS0601 dimmer _TZE284_nqqylykc."""

    signature = copy.deepcopy(TuyaSingleSwitchDimmerGPWithED00.signature)
    signature[MODELS_INFO] = [("_TZE284_nqqylykc", "TS0601")]

    replacement = copy.deepcopy(TuyaSingleSwitchDimmerGPWithED00.replacement)
    replacement[ENDPOINTS][1][INPUT_CLUSTERS] = [
        TuyaLevelControlManufClusterMax if c is TuyaLevelControlManufCluster
        else TuyaInWallLevelControlMaxNM if c is TuyaInWallLevelControlNM
        else c
        for c in replacement[ENDPOINTS][1][INPUT_CLUSTERS]
    ]
