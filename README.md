ZHA quirk: Tuya TS0601 dimmer `_TZE284_nqqylykc`
Getting the newer firmware of the Tuya single-gang Zigbee dimmer (`_TZE284_nqqylykc`, often sold as Avatto ZDMS16-1) working in Home Assistant ZHA, with on/off and dimming.
The problem
I added a new dimmer to Home Assistant (ZHA). My three existing dimmers of the same type worked fine, but the new one only showed a Firmware entity. There was no light entity, so I couldn't switch or dim it.
Comparing the devices showed why:
	Working dimmers	New dimmer
Manufacturer	`_TZE204_nqqylykc`	`_TZE284_nqqylykc`
Firmware	`0x0000004a`	`0x0000004e`
Input clusters, endpoint 1	`0x0000, 0x0004, 0x0005, 0xEF00`	`0x0000, 0x0004, 0x0005, 0xEF00, 0xED00`
Quirk applied	`TuyaSingleSwitchDimmerGP`	none
The new firmware has a different manufacturer string and an extra cluster (`0xED00`). zha-quirks 2.4.1 doesn't recognise this combination, so no quirk is applied. Without a quirk, ZHA doesn't know that the Tuya cluster `0xEF00` carries on/off and brightness, so it creates no light.
How to check if you have the same problem
Go to Settings → Devices & services → Zigbee Home Automation, open the device and download its diagnostics (⋮ → Download diagnostics). If you see this, the quirk below is what you need:
```json
"manufacturer": "_TZE284_nqqylykc",
"model": "TS0601",
"quirk_applied": false,
"quirk_class": "zigpy.device.ZigbeeDevice"
```
The fix: a custom quirk
zha-quirks already has a matching quirk for the variant with the `0xED00` cluster: `TuyaSingleSwitchDimmerGPWithED00`. It just doesn't list `_TZE284_nqqylykc`. The custom quirk in this repo reuses that class with the right manufacturer, and adds two extras:
Maximum brightness (data point 5) as an attribute, alongside the existing minimum brightness (DP 3) and bulb type (DP 4).
Optional brightness scaling (`DP_MAX`), for lamps that stop getting brighter before 100%.
Installation
1. Add the quirk file
Using the File editor app (or Samba/SSH), create a folder `custom_zha_quirks` in your config folder. Put `ts0601_dimmer_tze284.py` in it:
```
/config/
├── configuration.yaml
└── custom_zha_quirks/
    └── ts0601_dimmer_tze284.py
```
> **Tip:** In the File editor, the config folder is called `/homeassistant/`, but inside Home Assistant itself it's `/config/`. So `/homeassistant/custom_zha_quirks/` in the File editor is `/config/custom_zha_quirks/` in your configuration.
2. Point ZHA to the folder
Add to `configuration.yaml`. If you already have a `zha:` section, add the line under it:
```yaml
zha:
  custom_quirks_path: /config/custom_zha_quirks/
```
Use the absolute path, starting with `/config/`. Check the config under Settings → System → Restart → Check configuration. If you see:
```
not a directory for dictionary value 'zha->custom_quirks_path'
```
then the folder isn't where the path says. A common mistake is creating it in a subfolder (for example `/config/config/custom_zha_quirks/`).
3. Restart Home Assistant
A full restart is needed. Reloading ZHA isn't enough.
4. Check
Open the device again. You should now see a light entity (e.g. `light.<your_dimmer>`), and diagnostics should show:
```json
"quirk_applied": true,
"quirk_class": "ts0601_dimmer_tze284:TuyaSingleSwitchDimmerGP_TZE284"
```
If the light still doesn't appear, remove the device from ZHA and pair it again.
Tuning the dimming range
Many LED lamps on a phase-cut dimmer barely change brightness in the upper part of the range. The quirk gives you three settings for this.
Bulb type (DP 4)
Set the dimmer to LED mode. This alone made a big difference for me. Run this action in Developer tools → Actions (YAML mode). Replace the IEEE address with your dimmer's address, which you'll find on the device page under Zigbee info:
```yaml
action: zha.set_zigbee_cluster_attribute
data:
  ieee: "a4:c1:38:xx:xx:xx:xx:xx"
  endpoint_id: 1
  cluster_id: 8
  cluster_type: in
  attribute: 61186   # 0xEF02 bulb_type
  value: 0           # 0 = LED, 1 = incandescent, 2 = halogen
```
Minimum / maximum brightness on the dimmer (DP 3 and DP 5)
Same action, with a value on a 0–255 scale:
Setting	`attribute`	Example `value`
Minimum brightness	`61185` (0xEF01)	`25` ≈ 10%
Maximum brightness	`61187` (0xEF03)	`204` ≈ 80%
> ⚠️ I mapped DP 5 as maximum brightness based on the Zigbee2MQTT definition of this dimmer family. I haven't verified it on firmware `0x4E` myself. Feedback is welcome.
Scaling in Home Assistant (`DP_MAX`)
If the lamp doesn't get brighter above, say, 80%, you can also scale the range inside the quirk. Then 1–100% in Home Assistant is spread over the part where the lamp actually dims. At the top of `ts0601_dimmer_tze284.py`:
```python
DP_MAX = 1000   # default: no scaling
DP_MAX = 800    # 100% in HA = 80% on the dimmer
```
Restart Home Assistant after changing it. This only affects control from Home Assistant: the dimmer's own touch button still goes to full brightness.
Tested with
Home Assistant 2026.11.2 (HA OS)
ZHA with zha-quirks 2.4.1, Home Assistant Connect ZBT-1
Dimmer `_TZE284_nqqylykc` / TS0601, firmware `0x0000004e`
Bonus: a dimmer that won't switch off in an automation
Not related to this quirk, but I hit it on the same evening. Another Tuya dimmer (`_TZE200_ykgar0ow`) ignored `light.turn_off` with a `transition`. Home Assistant showed it as off, and a minute later the dimmer reported itself as on again. Switching it off without `transition` works. If a dimmer "comes back on" after an off command, try removing the transition for that light.
Getting this into zha-quirks
The proper long-term fix is adding `("_TZE284_nqqylykc", "TS0601")` to `TuyaSingleSwitchDimmerGPWithED00` in `zhaquirks/tuya/ts0601_dimmer.py` of zha-device-handlers. Once that's merged into a Home Assistant release, you can remove this custom quirk again. Remove the folder and the `custom_quirks_path` line, then restart.
License
MIT. Use at your own risk.
