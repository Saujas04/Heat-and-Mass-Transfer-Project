# 5. Electronics and wiring

## Three separate supplies

| Supply | Powers |
| --- | --- |
| **12 V SMPS, ≥ 15 A** (behind RCCB + MCB) | Heaters (direct), pump (always on), fans (through the driver) |
| **24 V adapter** | The two ISM-12 thermocouple transmitters |
| **USB 5 V** from the laptop | Arduino Uno and the sensor boards |

The heaters are **wired directly to the SMPS**. The Arduino does not switch them, and the "160 W" typed into the HMI is only used by the feedforward. Each heater is ≈ 3.6 Ω, so the four in parallel are 0.9 Ω and draw 13.3 A at 12 V.

## Sensors

| Probe | Type | Converter | Location |
| --- | --- | --- | --- |
| TC1, TC2 | K | MAX6675 (SPI) | Block, 40 / 20 mm above the chip face |
| TC3 | T | MCP9600 (I²C, 0x60) | Waterbath inlet |
| TC4, TC5 | T | ISM-12 (0–5 V = 0–100 °C) | Waterbath outlet / after the radiators |
| TC6 | K | MAX6675 (SPI) | Room air |
| FT-101 | Hall-effect pulse flow meter | Interrupt pin | After the waterbath |

## Arduino Uno pin map

| Pin | Connection |
| --- | --- |
| D2 | Flow meter pulses (INT0), counted in a 1 s window |
| D4 / D5 / D6 | MAX6675 chip-select for TC1 / TC2 / TC6 |
| D12 / D13 | MAX6675 SO / SCK (shared bus) |
| D9 | Fan driver PWM (≈ 490 Hz) |
| A0 / A1 | ISM-12 outputs for TC4 / TC5 |
| A4 / A5 | MCP9600 SDA / SCL for TC3 |
| USB | 5 V power and serial link (115 200 baud) to the HMI |

## Fans

Both fans are 120 mm: an **ARCTIC P12 Slim** (max 2100 rpm) and an **ARCTIC P12 Pro** (max 3000 rpm). They are driven by an **optocoupler-isolated MOSFET module** that switches their 12 V supply at ≈ 490 Hz from D9. They are not driven through their 4-pin PWM input. There is no tachometer feedback, so the HMI estimates rpm from the duty.

## Ground groups

- **12 V power ground:** stays inside the SMPS circuit.
- **24 V ground:** the adapter's negative and pin 4 of each ISM-12.
- **Logic ground:** the Uno, the sensor boards, pin 1 of each ISM-12, and the fan driver's signal ground.

The optocoupler driver and the isolated ISM-12 transmitters keep these three groups apart.

## Known issues found in the run

- **The MAX6675 boards read 8–9 °C low when cold**, even on the bench with no heaters, and recovered once warm. The boards may be counterfeit, or the probe junctions may be weak. The MAX6675 also ties the probe's negative lead to its ground, so bare tips touching the same aluminium block end up electrically joined.
- **TC3 is wired with reversed polarity.** Warm its tip by hand; if the reading drops, swap the leads at the MCP9600.
- **ISM-12 scaling uses the Uno's USB 5 V as the ADC reference** (4.8–5.1 V). Unless VREF is measured, TC4 and TC5 carry up to ±4 % scale error. Most of it cancels in TC4 − TC5.
