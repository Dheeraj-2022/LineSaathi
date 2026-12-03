# OEM manual retrieval (real Indian OEM manuals)

Generated 2026-12-02 23:14 by `python -m app.eval.manual_retrieval`.

Manuals loaded: Bharat Bijlee BL60 AC VFD User Manual, CG Emotron VS Series AC Drive User Manual, LMW LL 20 Series Turning & Turnmill Centre (product brochure 2026), Kirloskar Mini Range Pump Installation, Operation and Maintenance Manual, L&T U-Power Omega Air Circuit Breaker User Manual, Bharat Bijlee BL61 Series AC VFD User Manual, L&T Cx2000 AC Drive User Manual (0.1-11 kW), L&T LTVF-Sx2000 AC Drive Operation Manual (30-90 kW).

**Top-1 correct page: 16/20** · top-3: 20/20 · machines without a manual that got another machine's manual cited: **0/3**

Same function as the agent's `search_manuals` tool (BM25 over sections, filtered to the machine on the work order). Expected pages were read from the PDFs (PDF page index).

| # | Machine | Lang | Technician says | Expected | Top result | Top-1 | Top-3 |
|---|---|---|---|---|---|---|---|
| 1 | VFD-10 | hi | BL60 drive pe OC1 aa raha hai, acceleration ke time over-current | BL60 p. 178 (Alarm code list: OC1) | Bharat Bijlee BL60 AC VFD User Manual (rev. IM-014 Ver.00 (01.07.2026)), Chapter 5 --- --- --- (part 2), pp. 177-178 | ✅ | ✅ |
| 2 | VFD-10 | en | O V three over-voltage during deceleration, what should I check | BL60 p. 180 (Alarm code list: OV3) | Bharat Bijlee BL60 AC VFD User Manual (rev. IM-014 Ver.00 (01.07.2026)), Chapter 5 --- --- --- (part 4), pp. 179-180 | ✅ | ✅ |
| 3 | VFD-25 | ta | BL61 drive-ல OC3 alarm வருது, deceleration time-ல | BL61 p. 201 (Alarm code list: OC3) | Bharat Bijlee BL61 Series AC VFD User Manual (rev. IM-015 Ver.00 (10.09.2026)), 7.2 Appendix 2 Alarm code list (part 2), pp. 200-201 | ✅ | ✅ |
| 4 | VFD-25 | en | GF output short to ground on the press pump drive | BL61 p. 203 (Alarm code list: GF) | Bharat Bijlee BL61 Series AC VFD User Manual (rev. IM-015 Ver.00 (10.09.2026)), 7.2 Appendix 2 Alarm code list (part 8), pp. 203-204 | ✅ | ✅ |
| 5 | VFD-25 | kn | OHT external overheat alarm ಬಂದಿದೆ, ಏನು ಮಾಡಬೇಕು | BL61 p. 202 (Alarm code list: OHT) | Bharat Bijlee BL61 Series AC VFD User Manual (rev. IM-015 Ver.00 (10.09.2026)), 7.2 Appendix 2 Alarm code list (part 6), p. 202 | ✅ | ✅ |
| 6 | VFD-03 | hi | conveyor drive pe over voltage trip ho raha hai, decel time | Cx2000 p. 171 (12.2 Fault remedy: over voltage) | L&T Cx2000 AC Drive User Manual (0.1-11 kW), Chapter 12 Troubleshoot and maintenance, p. 171 | ✅ | ✅ |
| 7 | VFD-03 | en | external fault signal input contact A closed, what is the remedy | Cx2000 p. 172 (12.2 Fault remedy: external fault) | L&T Cx2000 AC Drive User Manual (0.1-11 kW), Chapter 12 Troubleshoot and maintenance, p. 172 | ✅ | ✅ |
| 8 | VFD-03 | te | cooling fan abnormity fault వచ్చింది, inverter overheat | Cx2000 p. 171 (12.2 Fault remedy: cooling fan) | L&T Cx2000 AC Drive User Manual (0.1-11 kW), Chapter 12 Troubleshoot and maintenance, p. 171 | ✅ | ✅ |
| 9 | VFD-16 | en | Over Current1 trip on the 160 press drive | Sx2000 p. 158 (9.2 Troubleshooting fault trips) | L&T LTVF-Sx2000 AC Drive Operation Manual (30-90 kW), 9.2 Troubleshooting Fault Trips, p. 158 | ✅ | ✅ |
| 10 | VFD-16 | hi | Ground Trip aa raha hai, motor insulation check karna hai kya | Sx2000 p. 158 (9.2 Troubleshooting fault trips) | L&T LTVF-Sx2000 AC Drive Operation Manual (30-90 kW), 9.3 Troubleshooting Other Faults (part 6), p. 160 | ❌ | ✅ |
| 11 | VFD-16 | ta | Low Voltage2 trip, input phase loss ஆயிருக்கா | Sx2000 p. 158 (9.2 Troubleshooting fault trips) | L&T LTVF-Sx2000 AC Drive Operation Manual (30-90 kW), 9.2 Troubleshooting Fault Trips (part 2), p. 158 | ✅ | ✅ |
| 12 | VFD-12 | hi | Emotron drive pe Err 2 aa raha, decel overcurrent | Emotron p. 165 (Chapter 9 fault table: Err02) | CG Emotron VS Series AC Drive User Manual, Chapter 9 Maintenance and Troubleshooting (part 2), pp. 165-166 | ✅ | ✅ |
| 13 | VFD-12 | kn | Err13 external equipment fault ಬಂದಿದೆ | Emotron p. 96, 167 (Chapter 9 fault table: Err13) | CG Emotron VS Series AC Drive User Manual, Chapter 9 Maintenance and Troubleshooting (part 5), p. 167 | ✅ | ✅ |
| 14 | VFD-12 | en | Err39 PTC motor temperature too high on the compressor drive | Emotron p. 128, 168 (Fault table: Err39) | CG Emotron VS Series AC Drive User Manual, Chapter 9 Maintenance and Troubleshooting (part 8), p. 168 | ✅ | ✅ |
| 15 | ACB-01 | en | maintenance schedule for the incomer air circuit breaker | Omega p. 129, 130 (7.1 Maintenance schedule) | L&T U-Power Omega Air Circuit Breaker User Manual, 7.1 Maintenance Schedule & Operations: (part 2), pp. 132-133 | ❌ | ✅ |
| 16 | ACB-01 | hi | ACB ka undervoltage trip indication kaise dekhe | Omega p. 91, 141 (Undervoltage trip indication) | L&T U-Power Omega Air Circuit Breaker User Manual, 4.2 Breaker Mounted Accessories (part 2), pp. 91-96 | ✅ | ✅ |
| 17 | ACB-01 | en | racking interlock with the panel door open, how do I rack out the breaker | Omega p. 13, 14, 117, 131, 143 (Door Racking Interlock defeat (p. 131), racking procedure (p. 117), parts (pp. 13-14)) | L&T U-Power Omega Air Circuit Breaker User Manual, 7.1 Maintenance Schedule & Operations:, pp. 130-133 | ✅ | ✅ |
| 18 | PMP-01 | hi | washer pump dry chal gaya, mechanical seal kharab ho sakta hai? | Kirloskar p. 2, 4 (Do not run the pump dry) | Kirloskar Mini Range Pump Installation, Operation and Maintenance Manual, Pages 9-12 (part 8), pp. 9-12 | ❌ | ✅ |
| 19 | PMP-01 | en | how do I prime the pump the first time | Kirloskar p. 4, 8 (Priming) | Kirloskar Mini Range Pump Installation, Operation and Maintenance Manual, Pages 1-2, pp. 1-2 | ❌ | ✅ |
| 20 | CNC-07 | en | LL 20 max turning length and swing over bed | LMW p. 5, 14, 15, 17 (Specifications) | LMW LL 20 Series Turning & Turnmill Centre (product brochure 2026) (rev. 2026), Pages 12-14 (part 11), pp. 12-14 | ✅ | ✅ |
| 21 | DRV-101 | en | FA81 safe torque off 1 loss on the ABB drive | no ABB ACS880 manual on file | (no result: 'no manual on file') | ✅ | ✅ |
| 22 | HPU-34 | ta | Bosch Rexroth hydraulic line-ல high pressure oil leak | no Bosch Rexroth manual on file | (no result: 'no manual on file') | ✅ | ✅ |
| 23 | DLT-04 | hi | Delta VFD-V pe OL2 motor overload | no Delta VFD-V manual on file | (no result: 'no manual on file') | ✅ | ✅ |
