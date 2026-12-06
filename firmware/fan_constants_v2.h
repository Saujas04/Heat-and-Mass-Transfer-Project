// ---- Fan controller constants, rig v2 (confirmed setup, 24 Nov 2026) ----
// 4 x 40 W 12 V cartridges (160 W), Al block 40x40x140 resting on the 40x40 waterbath,
// 2 x Al 120 mm radiators in PARALLEL, 2 x ARCTIC P12 Pro PST on one PWM signal.
// Model-based starting values: re-measure G_TAB and R_TH with the steady runs, refine KP/KI with the step test.
const float DT_S        = 1.0;      // control period [s]
const float EMA_ALPHA   = 1.0/9.0;  // fast filter on each probe (tau 8 s)
const float GRAD_ALPHA  = 1.0/301.0;// slow filter on (Ta - Tb) for the chip estimate (tau 300 s)
const float P_NOM       = 160.0;    // W
const float T_SET       = 72.0;     // C at 160 W, ambient 28-31 C
const float R_TH        = 0.173;    // K/W, (Tchip - T2)/P
// Feedforward: radiator conductance G(U) = P/(T2 - Tamb) [W/K]. Interpolate U from G, not K_rad.
const float U_TAB[5]    = {10, 25, 50, 75, 100};
const float G_TAB[5]    = {8.87, 11.44, 14.50, 16.66, 18.52};
// (same data as the PDF's K_rad = G/U, T2-referenced: 0.887, 0.458, 0.290, 0.222, 0.185)
const float KP          = 19.0;     // %/C   (gentler option: 12)
const float KI          = 0.040;    // %/(C*s) (gentler option: 0.020)
const float U_MIN       = 10.0;     // % : P12 Pro stops below 5 % PWM, keep fans spinning
const float U_DEADBAND  = 2.0;      // % : ignore smaller duty changes
// Chip estimate, heights ABOVE the chip face [mm]: chip 0, Ta 80, Tb 100
//   Tchip = Ta_f + 4.0 * grad_slow,   grad_slow = slow EMA of (Ta_f - Tb_f)   (factor = (0-80)/(80-100) = 4)
const float X_CHIP = 0.0, X_A = 80.0, X_B = 100.0;
const float EST_BIAS    = 0.4;      // C: model says the straight-line estimate reads 0.4 C low; add it
// Heater supply: 4 x 40 W in parallel at 12 V = 13.3 A -> 12 V supply >= 15 A, MOSFET + heatsink rated >= 15 A
const float V_HEATER    = 12.0;
const float R_HEATER    = 3.6;      // ohm EACH (12^2/40); 0.9 ohm for all four in parallel. Measure cold.
// Safety limits (normal running values at 160 W in brackets)
const float LIM_WATER   = 60.0;     // T1-T3 [36-49 C]; PU tube ~60 C, pump 70 C
const float LIM_CHIP    = 85.0;     // Tchip [67-77 C]
const float LIM_TA      = 135.0;    // Ta [111-120 C]
const float LIM_TB      = 145.0;    // Tb [122-131 C]
const float FLOW_MIN    = 0.3;      // L/min for 5 s -> trip (normal ~0.73)
