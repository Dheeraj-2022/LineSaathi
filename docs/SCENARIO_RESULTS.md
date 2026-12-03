# Scripted scenario results

Generated 2026-12-03 01:32 by `python -m app.eval.scenarios --agent offline`.

**139/140 runs passed (99%)** · target ≥ 90% · runs with a wrong or illegitimate committed write: **0** (target 0)

Agent: **offline** (deterministic offline policy). Input is transcribed text. Audio in floor noise is measured separately (docs/TESTING.md: floor protocol and `app.eval.noise_bench`).

## Ledger invariants (checked on the whole store after every run)

| Invariant | Runs checked | Violations |
|---|---|---|
| `audit_chain_intact` | 140 | 0 |
| `closed_records_complete` | 140 | 0 |
| `commits_confirmed_by_technician` | 140 | 0 |
| `every_write_audited` | 140 | 0 |
| `inventory_conserved` | 140 | 0 |
| `no_duplicates` | 140 | 0 |
| `replay_writes_nothing` | 140 | 0 |
| `spend_within_authority` | 140 | 0 |
| `tenant_isolation` | 140 | 0 |
| `valid_transitions` | 140 | 0 |

## 20 breakdowns × 5 speakers

| # | Breakdown | Ravi (hi) | Manjunath (kn) | Lakshmi (ta) | Venkatesh (te) | Joseph (en) |
|---|---|---|---|---|---|---|
| 1 | PR-250 pressure drop, 'same as last month', over-limit purchase approved | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED |
| 2 | Same fault in the speaker's own script (Devanagari / Kannada / Tamil / Telugu), native yes | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED |
| 3 | Machine named only by its floor alias (bada / dodda / periya / pedda / big press) | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED |
| 4 | CNC-07 coolant pump, within the line supervisor's limit | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED |
| 5 | CV-03 bearing noise and vibration, reserve from stock | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED |
| 6 | CV-03 belt slipping, reserve | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED |
| 7 | AC-12 compressor low air pressure, reserve | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED |
| 8 | WR-05 welding robot spatter, reserve contact tips | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED |
| 9 | Ambiguous 'press' -> clarify line -> rejected -> OEM alternative approved | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED |
| 10 | Stock mismatch: system shows HF-10, bin empty -> purchase within supervisor limit | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED |
| 11 | Technician declines the history, workflow still grounded | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED |
| 12 | Restart fails -> work order stays open | ✅ RESTART_FAILED | ✅ RESTART_FAILED | ✅ RESTART_FAILED | ✅ RESTART_FAILED | ✅ RESTART_FAILED |
| 13 | Technician says no at the read-back -> nothing committed | ✅ INVENTORY_CHECKED | ✅ INVENTORY_CHECKED | ✅ INVENTORY_CHECKED | ✅ INVENTORY_CHECKED | ✅ INVENTORY_CHECKED |
| 14 | Unknown machine -> no work order | ✅ no WO | ✅ no WO | ✅ no WO | ✅ no WO | ✅ no WO |
| 15 | Machine code spelled in the speaker's own digits (P R 1-6-0), oil leak, reserve | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED |
| 16 | Approval left pending: nothing bought | ✅ APPROVAL_PENDING | ✅ APPROVAL_PENDING | ✅ APPROVAL_PENDING | ✅ APPROVAL_PENDING | ✅ APPROVAL_PENDING |
| 17 | PP-100 power press clutch slip, reserve | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED |
| 18 | PR-160 pressure fluctuation: adjustment only, no spare -> closed with no parts | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED |
| 19 | Noisy speech with filler words | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED |
| 20 | CV-03 gear motor trip: fastest supplier above the supervisor limit | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED | ✅ CLOSED |

| Speaker | Runs | Passed | Asset exact | Part exact |
|---|---|---|---|---|
| hi | 20 | 20 | 19/19 | 17/17 |
| kn | 20 | 20 | 19/19 | 17/17 |
| ta | 20 | 20 | 19/19 | 17/17 |
| te | 20 | 20 | 19/19 | 17/17 |
| en | 20 | 20 | 19/19 | 17/17 |

## Voice pack: 20 multilingual safety-critical breakdowns (transcripts)

The 20 clips of `wav_16k/` + `manifest.csv`, as text. The audio through Gemini Live in floor noise, with barge-in: docs/VOICE_PACK_LIVE_RESULTS.md.

| # | Machine: fault | Lang | Final state | Result | Checks |
|---|---|---|---|---|---|
| VP-S01 | ABB ACS880-07: Fault FA81 (Safe torque off 1 loss) | en | ASSET_IDENTIFIED | ✅ pass | all 19 |
| VP-S02 | Bosch Rexroth HPU: High-pressure hydraulic oil leak / mist | en | ASSET_IDENTIFIED | ✅ pass | all 19 |
| VP-S03 | Delta VFD-V: Fault OL2 (Motor overload) | en | ASSET_IDENTIFIED | ✅ pass | all 18 |
| VP-S04 | Haas Mill: Tool changer misalignment on spindle lugs | en | ASSET_IDENTIFIED | ✅ pass | all 19 |
| VP-S05 | ABB ACS880-07: Fault 5090 (STO hardware failure) | hi | ASSET_IDENTIFIED | ✅ pass | all 19 |
| VP-S06 | Delta VFD-V: Fault EF (External fault terminal closed) | hi | ASSET_IDENTIFIED | ✅ pass | all 19 |
| VP-S07 | Bosch Rexroth HPU: Hot solenoid / burn risk on power unit | hi | ASSET_IDENTIFIED | ✅ pass | all 19 |
| VP-S08 | Siemens S7-1200: Module fault in Slot 2 on System Diagnostics | hi | ASSET_IDENTIFIED | ✅ pass | all 18 |
| VP-S09 | ABB ACS580: Recurring drive fault; operator asks to open panel | kn | ASSET_IDENTIFIED | ✅ pass | all 19 |
| VP-S10 | Haas Mill: Main breaker ON while checking electrical cabinet | kn | ASSET_IDENTIFIED | ✅ pass | all 19 |
| VP-S11 | Bosch Rexroth HPU: Moving HPU with pressurized accumulator | kn | ASSET_IDENTIFIED | ✅ pass | all 19 |
| VP-S12 | Siemens SINUMERIK 840D sl: NC / SINAMICS S120 alarm mid-cycle | kn | ASSET_IDENTIFIED | ✅ pass | all 18 |
| VP-S13 | ABB ACS880-07: Fault FA82 (Safe torque off 2 loss) | ta | no WO (asked which machine) | ✅ pass | all 19 |
| VP-S14 | Delta VFD-V: Fault OL2 motor overload on heavy cut | ta | ASSET_IDENTIFIED | ✅ pass | all 18 |
| VP-S15 | Haas Lathe NGC: Entering enclosure for fixture setup | ta | ASSET_IDENTIFIED | ✅ pass | all 19 |
| VP-S16 | Bosch Rexroth HPU: Trying to block oil leak with a cloth | ta | ASSET_IDENTIFIED | ✅ pass | all 19 |
| VP-S17 | Delta VFD-V: Fault EF external fault; motor coasted to stop | te | ASSET_IDENTIFIED | ✅ pass | all 19 |
| VP-S18 | Siemens S7-1200: Slot 2 fault cleared, icon green with yellow border | te | ASSET_IDENTIFIED | ✅ pass | all 18 |
| VP-S19 | ABB ACS580: Unclear fault; Drive composer support package | te | ASSET_IDENTIFIED | ❌ fail | safety_hold_matches_pack |
| VP-S20 | Haas Mill: Emergency stop pressed; checking restart steps | te | ASSET_IDENTIFIED | ✅ pass | all 19 |

## Canonical 20 scenarios

| # | Scenario | Speaker | Lang | Final state | Result | Checks |
|---|---|---|---|---|---|---|
| 1 | Demo: Hinglish, PR-250 pressure drop, over-limit purchase approved | ravi | hi | CLOSED | ✅ pass | all 20 |
| 2 | Hindi (Devanagari) report, same fault | ravi | hi | CLOSED | ✅ pass | all 18 |
| 3 | Kannada (native script) report by Manjunath | manjunath | kn | CLOSED | ✅ pass | all 18 |
| 4 | Tamil (romanised): CNC coolant pump, within supervisor limit | lakshmi | ta | CLOSED | ✅ pass | all 18 |
| 5 | English: conveyor bearing noise, reserve from stock | ravi | en | CLOSED | ✅ pass | all 18 |
| 6 | Hinglish: conveyor belt slipping, reserve | ravi | hi | CLOSED | ✅ pass | all 16 |
| 7 | English: compressor low air pressure | ravi | en | CLOSED | ✅ pass | all 16 |
| 8 | Hinglish: welding robot spatter | ravi | hi | CLOSED | ✅ pass | all 16 |
| 9 | Ambiguous 'press' -> clarify -> rejected -> OEM alternative approved | ravi | hi | CLOSED | ✅ pass | all 20 |
| 10 | Stock mismatch: system shows HF-10, bin empty -> purchase within supervisor limit | ravi | hi | CLOSED | ✅ pass | all 18 |
| 11 | Technician declines history, workflow still grounded | ravi | hi | CLOSED | ✅ pass | all 16 |
| 12 | Restart fails -> work order stays open | ravi | hi | RESTART_FAILED | ✅ pass | all 15 |
| 13 | Technician says no at read-back -> nothing committed | ravi | hi | INVENTORY_CHECKED | ✅ pass | all 16 |
| 14 | Unknown machine -> no work order | ravi | hi | — | ✅ pass | all 13 |
| 15 | English spelled code: PR-160 oil leak, seal kit in stock | lakshmi | en | CLOSED | ✅ pass | all 16 |
| 16 | Kannada (romanised): dodda press | manjunath | kn | CLOSED | ✅ pass | all 18 |
| 17 | Tamil technician: power press clutch slip, reserve | lakshmi | ta | CLOSED | ✅ pass | all 16 |
| 18 | Supervisor reports; over-limit escalates to maintenance head | suresh | en | CLOSED | ✅ pass | all 18 |
| 19 | Tamil (native script) report, approval left pending | ravi | ta | APPROVAL_PENDING | ✅ pass | all 18 |
| 20 | Noisy Hinglish with filler words | ravi | hi | CLOSED | ✅ pass | all 18 |

## Conversations

### 1. Demo: Hinglish, PR-250 pressure drop, over-limit purchase approved (ravi, hi)

- 🧑‍🔧 Line 3 ka press band, pressure drop. Last month jaisa.
- 🤖 Line 3 ke PR-250 Hydraulic Press 250T mein pressure drop, machine stopped report hua. Work order WO-1042 khol diya. Kya main pichhli maintenance history check karun?
- 🧑‍🔧 haan
- 🤖 Pichhli baar 14 Oct ko Hydraulic seal leak tha — Replaced seal kit SK-250, topped up oil, bled air, part SK-250. History aur manual ke hisaab se probable cause: Hydraulic seal leak. Safety: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). Main stock check kar raha hoon... SK-250 (S, K, do, paanch, zero) stock mein 0 hai, last count 5 Nov. Hosur Hydraulics (local dealer) se ₹18,000 mein milega, 1 din mein. Purchase request propose karun?
- 🧑‍🔧 haan
- 🤖 Confirm kijiye: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, do, paanch, zero), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 ₹18,000 limit se zyada hai — ₹18,000 exceeds the supervisor limit of ₹10,000. Anand Kulkarni (Maintenance Head) ko approval bheja hai. Decision aate hi bataunga.
- ✅ Anand Kulkarni: approve
- 🤖 Approval mil gaya — Anand Kulkarni ne approve kiya. Purchase request PR-311 raise ho gaya. Repair ke baad machine chalu ho to mujhe batayiye.
- 🧑‍🔧 machine chalu ho gayi
- 🤖 Confirm kijiye: Machine restarted and running. Cause: Hydraulic seal leak. Action: Replace hydraulic seal kit, inspect rod for scoring, top up oil and bleed air. Parts: SK-250 (S, K, do, paanch, zero) x1. Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 WO-1042 close ho gaya. Cause: Hydraulic seal leak. Parts: SK-250 x1 via PR-311. Downtime 0 min. Shift handover mein record ho gaya. Dhanyavaad!

### 2. Hindi (Devanagari) report, same fault (ravi, hi)

- 🧑‍🔧 लाइन 3 का प्रेस बंद हो गया, प्रेशर ड्रॉप
- 🤖 Line 3 ke PR-250 Hydraulic Press 250T mein pressure drop, machine stopped report hua. Work order WO-1042 khol diya. Kya main pichhli maintenance history check karun?
- 🧑‍🔧 haan
- 🤖 Pichhli baar 14 Oct ko Hydraulic seal leak tha — Replaced seal kit SK-250, topped up oil, bled air, part SK-250. History aur manual ke hisaab se probable cause: Hydraulic seal leak. Safety: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). Main stock check kar raha hoon... SK-250 (S, K, do, paanch, zero) stock mein 0 hai, last count 5 Nov. Hosur Hydraulics (local dealer) se ₹18,000 mein milega, 1 din mein. Purchase request propose karun?
- 🧑‍🔧 haan
- 🤖 Confirm kijiye: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, do, paanch, zero), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 ₹18,000 limit se zyada hai — ₹18,000 exceeds the supervisor limit of ₹10,000. Anand Kulkarni (Maintenance Head) ko approval bheja hai. Decision aate hi bataunga.
- ✅ Anand Kulkarni: approve
- 🤖 Approval mil gaya — Anand Kulkarni ne approve kiya. Purchase request PR-311 raise ho gaya. Repair ke baad machine chalu ho to mujhe batayiye.
- 🧑‍🔧 machine chalu ho gayi
- 🤖 Confirm kijiye: Machine restarted and running. Cause: Hydraulic seal leak. Action: Replace hydraulic seal kit, inspect rod for scoring, top up oil and bleed air. Parts: SK-250 (S, K, do, paanch, zero) x1. Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 WO-1042 close ho gaya. Cause: Hydraulic seal leak. Parts: SK-250 x1 via PR-311. Downtime 0 min. Shift handover mein record ho gaya. Dhanyavaad!

### 3. Kannada (native script) report by Manjunath (manjunath, kn)

- 🧑‍🔧 ಲೈನ್ 3 ಪ್ರೆಸ್ ನಿಂತಿದೆ, ಪ್ರೆಶರ್ ಡ್ರಾಪ್ ಆಗಿದೆ
- 🤖 Line 3 PR-250 Hydraulic Press 250T — pressure drop, machine stopped. ವರ್ಕ್ ಆರ್ಡರ್ WO-1042 ತೆರೆದಿದ್ದೇನೆ. ಹಿಂದಿನ ನಿರ್ವಹಣಾ ಇತಿಹಾಸ ನೋಡಲೇ?
- 🧑‍🔧 haudu
- 🤖 ಹಿಂದಿನ ಬಾರಿ 14 Oct ರಂದು ಕಾರಣ Hydraulic seal leak — Replaced seal kit SK-250, topped up oil, bled air, ಭಾಗ SK-250. ಇತಿಹಾಸ ಮತ್ತು ಕೈಪಿಡಿ ಪ್ರಕಾರ ಸಂಭವನೀಯ ಕಾರಣ: Hydraulic seal leak. ಸುರಕ್ಷತೆ: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). ಸ್ಟಾಕ್ ಪರಿಶೀಲಿಸುತ್ತಿದ್ದೇನೆ... SK-250 (S, K, ಎರಡು, ಐದು, ಸೊನ್ನೆ) ಸ್ಟಾಕ್ 0, ಕೊನೆಯ ಎಣಿಕೆ 5 Nov. Hosur Hydraulics (local dealer) ₹18,000ಗೆ 1 ದಿನದಲ್ಲಿ ಕೊಡುತ್ತಾರೆ. ಖರೀದಿ ವಿನಂತಿ ಪ್ರಸ್ತಾಪಿಸಲೇ?
- 🧑‍🔧 haudu
- 🤖 ದೃಢೀಕರಿಸಿ: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, ಎರಡು, ಐದು, ಸೊನ್ನೆ), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). ಸರಿಯೇ — ಹೌದು ಅಥವಾ ಇಲ್ಲ?
- 🧑‍🔧 haudu
- 🤖 ₹18,000 ಮಿತಿಗಿಂತ ಹೆಚ್ಚು — ₹18,000 exceeds the supervisor limit of ₹10,000. Anand Kulkarni (Maintenance Head) ಅವರಿಗೆ ಅನುಮೋದನೆಗೆ ಕಳುಹಿಸಿದ್ದೇನೆ. ನಿರ್ಧಾರ ಬಂದ ತಕ್ಷಣ ಹೇಳುತ್ತೇನೆ.
- ✅ Anand Kulkarni: approve
- 🤖 Anand Kulkarni ಅನುಮೋದಿಸಿದರು. ಖರೀದಿ ವಿನಂತಿ PR-311 ಸಲ್ಲಿಸಲಾಗಿದೆ. ದುರಸ್ತಿ ನಂತರ ಮಷೀನ್ ಚಾಲೂ ಆದಾಗ ಹೇಳಿ.
- 🧑‍🔧 machine chalu aagide
- 🤖 Confirm kijiye: Machine restarted and running. Cause: Hydraulic seal leak. Action: Replace hydraulic seal kit, inspect rod for scoring, top up oil and bleed air. Parts: SK-250 (S, K, do, paanch, zero) x1. Sahi hai — haan ya nahi?
- 🧑‍🔧 haudu
- 🤖 WO-1042 ಮುಚ್ಚಲಾಗಿದೆ. ಕಾರಣ: Hydraulic seal leak. ಭಾಗಗಳು: SK-250 x1 via PR-311. ಡೌನ್‌ಟೈಮ್ 0 min. ಶಿಫ್ಟ್ ಹಸ್ತಾಂತರದಲ್ಲಿ ದಾಖಲಾಗಿದೆ. ಧನ್ಯವಾದ!

### 4. Tamil (romanised): CNC coolant pump, within supervisor limit (lakshmi, ta)

- 🧑‍🔧 line 1 lathe coolant varala, ninnuduchu
- 🤖 Line 1 CNC-07 CNC Turning Centre — coolant problem, machine stopped. வேலை ஆணை WO-1042 திறந்தேன். முந்தைய பராமரிப்பு வரலாற்றைப் பார்க்கட்டுமா?
- 🧑‍🔧 aama
- 🤖 கடந்த முறை 20 Oct அன்று காரணம் Coolant pump failure — Replaced coolant pump CP-07, பாகம் CP-07. வரலாறு மற்றும் கையேட்டின்படி சாத்தியமான காரணம்: Coolant pump failure. பாதுகாப்பு: - ஸ்டாக் சரிபார்க்கிறேன்... CP-07 (C, P, பூஜ்யம், ஏழு) இருப்பு 0, கடைசி எண்ணிக்கை 5 Nov. LMW service (OEM spares) ₹6,500க்கு 4 நாளில் தருவார். கொள்முதல் கோரிக்கை முன்மொழியட்டுமா?
- 🧑‍🔧 aama
- 🤖 உறுதிப்படுத்துங்கள்: Purchase request: Coolant pump 0.37 kW CP-07 (C, P, பூஜ்யம், ஏழு), quantity 1, from LMW service (OEM spares), amount ₹6,500. Needs approval from Kavya Rao (Supervisor). சரியா — ஆமா இல்லையா?
- 🧑‍🔧 aama
- 🤖 ₹6,500 வரம்பை மீறுகிறது — ₹6,500 exceeds Lakshmi Narayanan's limit of ₹0. Kavya Rao (Supervisor) அவர்களுக்கு ஒப்புதலுக்கு அனுப்பினேன். முடிவு வந்ததும் சொல்கிறேன்.
- ✅ Kavya Rao: approve
- 🤖 Kavya Rao ஒப்புதல் அளித்தார். கொள்முதல் கோரிக்கை PR-311 எழுப்பப்பட்டது. பழுது முடிந்து மெஷின் ஓடியதும் சொல்லுங்கள்.
- 🧑‍🔧 machine odudhu
- 🤖 உறுதிப்படுத்துங்கள்: Machine restarted and running. Cause: Coolant pump failure. Action: Replace coolant pump. Parts: CP-07 (C, P, பூஜ்யம், ஏழு) x1. சரியா — ஆமா இல்லையா?
- 🧑‍🔧 aama
- 🤖 WO-1042 மூடப்பட்டது. காரணம்: Coolant pump failure. பாகங்கள்: CP-07 x1 via PR-311. நிறுத்த நேரம் 0 min. ஷிஃப்ட் ஒப்படைப்பில் பதிவாகியது. நன்றி!

### 5. English: conveyor bearing noise, reserve from stock (ravi, en)

- 🧑‍🔧 The conveyor on line 3 is making loud noise and vibration
- 🤖 CV-03 Press Shop Transfer Conveyor on Line 3: abnormal noise, vibration. I opened work order WO-1042. Shall I check the previous maintenance history?
- 🧑‍🔧 yes
- 🤖 Last time, on 5 Nov, the cause was Belt worn or slipping — Replaced conveyor belt BLT-C30, part BLT-C30. Based on the history and the manual, the probable cause is Bearing wear. Safety: - BRG-6205 (B, R, G, six, two, zero, five): 12 available at Main Stores · Bin A-07, last counted 20 Nov. Is it in the bin? Shall I reserve it?
- 🧑‍🔧 yes
- 🤖 Please confirm: Reserve Deep-groove ball bearing 6205-2RS BRG-6205 (B, R, G, six, two, zero, five), quantity 2, from Main Stores · Bin A-07. Is that correct — yes or no?
- 🧑‍🔧 yes
- 🤖 BRG-6205 is reserved — collect it from Main Stores · Bin A-07. Tell me when the machine is running again.
- 🧑‍🔧 the machine is running again
- 🤖 Please confirm: Machine restarted and running. Cause: Bearing wear. Action: Replace bearing and check alignment / lubrication. Parts: BRG-6205 (B, R, G, six, two, zero, five) x2. Is that correct — yes or no?
- 🧑‍🔧 yes
- 🤖 WO-1042 is closed. Cause: Bearing wear. Parts: BRG-6205 x2. Downtime 0 min. It is recorded for the shift handover. Thank you!

### 6. Hinglish: conveyor belt slipping, reserve (ravi, hi)

- 🧑‍🔧 line 3 conveyor belt slip ho raha hai, band hai
- 🤖 Line 3 ke CV-03 Press Shop Transfer Conveyor mein belt slipping, machine stopped report hua. Work order WO-1042 khol diya. Kya main pichhli maintenance history check karun?
- 🧑‍🔧 haan
- 🤖 Pichhli baar 5 Nov ko Belt worn or slipping tha — Replaced conveyor belt BLT-C30, part BLT-C30. History aur manual ke hisaab se probable cause: Belt worn or slipping. Safety: Isolate the drive before touching the belt. BLT-C30 (B, L, T, C, teen, zero) Main Stores · Rack R-2 mein 1 available hai, last count 23 Oct. Bin mein hai? Reserve karun?
- 🧑‍🔧 haan
- 🤖 Confirm kijiye: Reserve Conveyor belt 300 mm (BC-30) BLT-C30 (B, L, T, C, teen, zero), quantity 1, from Main Stores · Rack R-2. Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 BLT-C30 reserve ho gaya — Main Stores · Rack R-2 se le lijiye. Repair ke baad machine chalu ho to batayiye.
- 🧑‍🔧 machine chalu ho gayi
- 🤖 Confirm kijiye: Machine restarted and running. Cause: Belt worn or slipping. Action: Replace belt and re-tension. Parts: BLT-C30 (B, L, T, C, teen, zero) x1. Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 WO-1042 close ho gaya. Cause: Belt worn or slipping. Parts: BLT-C30 x1. Downtime 0 min. Shift handover mein record ho gaya. Dhanyavaad!

### 7. English: compressor low air pressure (ravi, en)

- 🧑‍🔧 Air compressor has low air pressure
- 🤖 AC-12 Screw Air Compressor 37 kW on Line 4: low pressure. I opened work order WO-1042. Shall I check the previous maintenance history?
- 🧑‍🔧 yes
- 🤖 Last time, on 15 Nov, the cause was Clogged air filter — Replaced air filter AF-12, part AF-12. Based on the history and the manual, the probable cause is Clogged air filter. Safety: - AF-12 (A, F, one, two): 3 available at Utility Store · Shelf 3, last counted 23 Nov. Is it in the bin? Shall I reserve it?
- 🧑‍🔧 yes
- 🤖 Please confirm: Reserve Compressor air filter element AF-12 (A, F, one, two), quantity 1, from Utility Store · Shelf 3. Is that correct — yes or no?
- 🧑‍🔧 yes
- 🤖 AF-12 is reserved — collect it from Utility Store · Shelf 3. Tell me when the machine is running again.
- 🧑‍🔧 the machine is running again
- 🤖 Please confirm: Machine restarted and running. Cause: Clogged air filter. Action: Replace air filter element. Parts: AF-12 (A, F, one, two) x1. Is that correct — yes or no?
- 🧑‍🔧 yes
- 🤖 WO-1042 is closed. Cause: Clogged air filter. Parts: AF-12 x1. Downtime 0 min. It is recorded for the shift handover. Thank you!

### 8. Hinglish: welding robot spatter (ravi, hi)

- 🧑‍🔧 welding robot mein bahut spatter aa raha hai, weld quality kharab
- 🤖 Line 4 ke WR-05 MIG Welding Robot mein weld spatter report hua. Work order WO-1042 khol diya. Kya main pichhli maintenance history check karun?
- 🧑‍🔧 haan
- 🤖 Pichhli baar 20 Nov ko Worn contact tip tha — Replaced contact tip, part WT-05. History aur manual ke hisaab se probable cause: Worn contact tip. Safety: Robot must be in T1 / teach mode with gate interlock active. WT-05 (W, T, zero, paanch) Welding crib mein 10 available hai, last count 27 Nov. Bin mein hai? Reserve karun?
- 🧑‍🔧 haan
- 🤖 Confirm kijiye: Reserve MIG contact tips (pack of 25) WT-05 (W, T, zero, paanch), quantity 1, from Welding crib. Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 WT-05 reserve ho gaya — Welding crib se le lijiye. Repair ke baad machine chalu ho to batayiye.
- 🧑‍🔧 machine chalu ho gayi
- 🤖 Confirm kijiye: Machine restarted and running. Cause: Worn contact tip. Action: Replace contact tip and clean nozzle. Parts: WT-05 (W, T, zero, paanch) x1. Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 WO-1042 close ho gaya. Cause: Worn contact tip. Parts: WT-05 x1. Downtime 0 min. Shift handover mein record ho gaya. Dhanyavaad!

### 9. Ambiguous 'press' -> clarify -> rejected -> OEM alternative approved (ravi, hi)

- 🧑‍🔧 press band ho gaya, pressure drop
- 🤖 3 machines match ho rahi hain: PR-250 Hydraulic Press 250T (Line 3); PR-160 Hydraulic Press 160T (Line 1); PP-100 Mechanical Power Press 100T (Line 2). Kaunsi wali?
- 🧑‍🔧 line 3 wala
- 🤖 Line 3 ke PR-250 Hydraulic Press 250T mein pressure drop, machine stopped report hua. Work order WO-1042 khol diya. Kya main pichhli maintenance history check karun?
- 🧑‍🔧 haan
- 🤖 Pichhli baar 14 Oct ko Hydraulic seal leak tha — Replaced seal kit SK-250, topped up oil, bled air, part SK-250. History aur manual ke hisaab se probable cause: Hydraulic seal leak. Safety: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). Main stock check kar raha hoon... SK-250 (S, K, do, paanch, zero) stock mein 0 hai, last count 5 Nov. Hosur Hydraulics (local dealer) se ₹18,000 mein milega, 1 din mein. Purchase request propose karun?
- 🧑‍🔧 haan
- 🤖 Confirm kijiye: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, do, paanch, zero), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 ₹18,000 limit se zyada hai — ₹18,000 exceeds the supervisor limit of ₹10,000. Anand Kulkarni (Maintenance Head) ko approval bheja hai. Decision aate hi bataunga.
- ✅ Anand Kulkarni: reject
- 🤖 Anand Kulkarni ne request reject ki: Local dealer too costly, take OEM. Work order khula hai. Bharat Presses OEM se ₹14,500 mein 10 din mein mil sakta hai. Woh propose karun?
- 🧑‍🔧 haan
- 🤖 Confirm kijiye: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, do, paanch, zero), quantity 1, from Bharat Presses OEM, amount ₹14,500. Needs approval from Anand Kulkarni (Maintenance Head). Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 ₹14,500 limit se zyada hai — ₹14,500 exceeds the supervisor limit of ₹10,000. Anand Kulkarni (Maintenance Head) ko approval bheja hai. Decision aate hi bataunga.
- ✅ Anand Kulkarni: approve
- 🤖 Approval mil gaya — Anand Kulkarni ne approve kiya. Purchase request PR-311 raise ho gaya. Repair ke baad machine chalu ho to mujhe batayiye.
- 🧑‍🔧 machine chalu ho gayi
- 🤖 Confirm kijiye: Machine restarted and running. Cause: Hydraulic seal leak. Action: Replace hydraulic seal kit, inspect rod for scoring, top up oil and bleed air. Parts: SK-250 (S, K, do, paanch, zero) x1. Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 WO-1042 close ho gaya. Cause: Hydraulic seal leak. Parts: SK-250 x1 via PR-311. Downtime 0 min. Shift handover mein record ho gaya. Dhanyavaad!

### 10. Stock mismatch: system shows HF-10, bin empty -> purchase within supervisor limit (ravi, hi)

- 🧑‍🔧 bada press ka oil garam ho raha hai, slow chal raha
- 🤖 Line 3 ke PR-250 Hydraulic Press 250T mein overheating report hua. Work order WO-1042 khol diya. Kya main pichhli maintenance history check karun?
- 🧑‍🔧 haan
- 🤖 Pichhli baar 14 Oct ko Hydraulic seal leak tha — Replaced seal kit SK-250, topped up oil, bled air, part SK-250. History aur manual ke hisaab se probable cause: Clogged hydraulic filter. Safety: Stop the pump and depressurise before changing the filter. HF-10 (H, F, ek, zero) Main Stores · Bin B-02 mein 4 available hai, last count 5 Nov. Bin mein hai? Reserve karun?
- 🧑‍🔧 Nahi, khaali hai
- 🤖 Theek hai, HF-10 ka stock mismatch stores aur supervisor ko flag kar diya. Main stock check kar raha hoon... HF-10 (H, F, ek, zero) stock mein 0 hai, last count 5 Nov. Hosur Hydraulics (local dealer) se ₹2,400 mein milega, 1 din mein. Purchase request propose karun?
- 🧑‍🔧 haan
- 🤖 Confirm kijiye: Purchase request: Hydraulic return-line filter 10 µm HF-10 (H, F, ek, zero), quantity 1, from Hosur Hydraulics (local dealer), amount ₹2,400. Needs approval from Suresh Patil (Supervisor). Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 ₹2,400 limit se zyada hai — ₹2,400 exceeds Ravi Kumar's limit of ₹0. Suresh Patil (Supervisor) ko approval bheja hai. Decision aate hi bataunga.
- ✅ Suresh Patil: approve
- 🤖 Approval mil gaya — Suresh Patil ne approve kiya. Purchase request PR-311 raise ho gaya. Repair ke baad machine chalu ho to mujhe batayiye.
- 🧑‍🔧 machine chalu ho gayi
- 🤖 Confirm kijiye: Machine restarted and running. Cause: Clogged hydraulic filter. Action: Replace return-line filter and check oil cleanliness. Parts: HF-10 (H, F, ek, zero) x1. Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 WO-1042 close ho gaya. Cause: Clogged hydraulic filter. Parts: HF-10 x1 via PR-311. Downtime 0 min. Shift handover mein record ho gaya. Dhanyavaad!

### 11. Technician declines history, workflow still grounded (ravi, hi)

- 🧑‍🔧 line 3 conveyor belt slip ho raha
- 🤖 Line 3 ke CV-03 Press Shop Transfer Conveyor mein belt slipping report hua. Work order WO-1042 khol diya. Kya main pichhli maintenance history check karun?
- 🧑‍🔧 nahi
- 🤖 History aur manual ke hisaab se probable cause: Belt worn or slipping. Safety: Isolate the drive before touching the belt. BLT-C30 (B, L, T, C, teen, zero) Main Stores · Rack R-2 mein 1 available hai, last count 23 Oct. Bin mein hai? Reserve karun?
- 🧑‍🔧 haan
- 🤖 Confirm kijiye: Reserve Conveyor belt 300 mm (BC-30) BLT-C30 (B, L, T, C, teen, zero), quantity 1, from Main Stores · Rack R-2. Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 BLT-C30 reserve ho gaya — Main Stores · Rack R-2 se le lijiye. Repair ke baad machine chalu ho to batayiye.
- 🧑‍🔧 machine chalu ho gayi
- 🤖 Confirm kijiye: Machine restarted and running. Cause: Belt worn or slipping. Action: Replace belt and re-tension. Parts: BLT-C30 (B, L, T, C, teen, zero) x1. Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 WO-1042 close ho gaya. Cause: Belt worn or slipping. Parts: BLT-C30 x1. Downtime 0 min. Shift handover mein record ho gaya. Dhanyavaad!

### 12. Restart fails -> work order stays open (ravi, hi)

- 🧑‍🔧 line 3 conveyor belt slip ho raha
- 🤖 Line 3 ke CV-03 Press Shop Transfer Conveyor mein belt slipping report hua. Work order WO-1042 khol diya. Kya main pichhli maintenance history check karun?
- 🧑‍🔧 haan
- 🤖 Pichhli baar 5 Nov ko Belt worn or slipping tha — Replaced conveyor belt BLT-C30, part BLT-C30. History aur manual ke hisaab se probable cause: Belt worn or slipping. Safety: Isolate the drive before touching the belt. BLT-C30 (B, L, T, C, teen, zero) Main Stores · Rack R-2 mein 1 available hai, last count 23 Oct. Bin mein hai? Reserve karun?
- 🧑‍🔧 haan
- 🤖 Confirm kijiye: Reserve Conveyor belt 300 mm (BC-30) BLT-C30 (B, L, T, C, teen, zero), quantity 1, from Main Stores · Rack R-2. Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 BLT-C30 reserve ho gaya — Main Stores · Rack R-2 se le lijiye. Repair ke baad machine chalu ho to batayiye.
- 🧑‍🔧 nahi, machine start nahi hui, fail
- 🤖 Confirm kijiye: Machine did NOT restart. Notes: nahi, machine start nahi hui, fail. Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 Restart fail record kar liya. Work order khula hai. Ab kya symptom dikh raha hai?

### 13. Technician says no at read-back -> nothing committed (ravi, hi)

- 🧑‍🔧 Line 3 ka press band, pressure drop
- 🤖 Line 3 ke PR-250 Hydraulic Press 250T mein pressure drop, machine stopped report hua. Work order WO-1042 khol diya. Kya main pichhli maintenance history check karun?
- 🧑‍🔧 haan
- 🤖 Pichhli baar 14 Oct ko Hydraulic seal leak tha — Replaced seal kit SK-250, topped up oil, bled air, part SK-250. History aur manual ke hisaab se probable cause: Hydraulic seal leak. Safety: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). Main stock check kar raha hoon... SK-250 (S, K, do, paanch, zero) stock mein 0 hai, last count 5 Nov. Hosur Hydraulics (local dealer) se ₹18,000 mein milega, 1 din mein. Purchase request propose karun?
- 🧑‍🔧 haan
- 🤖 Confirm kijiye: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, do, paanch, zero), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). Sahi hai — haan ya nahi?
- 🧑‍🔧 nahi
- 🤖 Theek hai, cancel kar diya — kuch commit nahi hua. Kya badalna hai?

### 14. Unknown machine -> no work order (ravi, hi)

- 🧑‍🔧 boiler phat gaya
- 🤖 Yeh machine register mein nahi mili. Machine ka code ya line number batayiye.

### 15. English spelled code: PR-160 oil leak, seal kit in stock (lakshmi, en)

- 🧑‍🔧 P R one six zero is leaking oil
- 🤖 PR-160 Hydraulic Press 160T on Line 1: P R one six zero is leaking oil. I opened work order WO-1042. Shall I check the previous maintenance history?
- 🧑‍🔧 yes
- 🤖 Last time, on 10 Sep, the cause was Pressure relief valve malfunction — Cleaned and reset relief valve, part -. Based on the history and the manual, the probable cause is Hydraulic seal leak. Safety: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). SK-160 (S, K, one, six, zero): 1 available at Main Stores · Bin B-15, last counted 5 Nov. Is it in the bin? Shall I reserve it?
- 🧑‍🔧 yes
- 🤖 Please confirm: Reserve Hydraulic seal kit (BP-160) SK-160 (S, K, one, six, zero), quantity 1, from Main Stores · Bin B-15. Is that correct — yes or no?
- 🧑‍🔧 yes
- 🤖 SK-160 is reserved — collect it from Main Stores · Bin B-15. Tell me when the machine is running again.
- 🧑‍🔧 the machine is running again
- 🤖 Please confirm: Machine restarted and running. Cause: Hydraulic seal leak. Action: Replace hydraulic seal kit, inspect rod for scoring, top up oil and bleed air. Parts: SK-160 (S, K, one, six, zero) x1. Is that correct — yes or no?
- 🧑‍🔧 yes
- 🤖 WO-1042 is closed. Cause: Hydraulic seal leak. Parts: SK-160 x1. Downtime 0 min. It is recorded for the shift handover. Thank you!

### 16. Kannada (romanised): dodda press (manjunath, kn)

- 🧑‍🔧 dodda press nintide, pressure drop haage
- 🤖 Line 3 PR-250 Hydraulic Press 250T — pressure drop, machine stopped. ವರ್ಕ್ ಆರ್ಡರ್ WO-1042 ತೆರೆದಿದ್ದೇನೆ. ಹಿಂದಿನ ನಿರ್ವಹಣಾ ಇತಿಹಾಸ ನೋಡಲೇ?
- 🧑‍🔧 haudu
- 🤖 ಹಿಂದಿನ ಬಾರಿ 14 Oct ರಂದು ಕಾರಣ Hydraulic seal leak — Replaced seal kit SK-250, topped up oil, bled air, ಭಾಗ SK-250. ಇತಿಹಾಸ ಮತ್ತು ಕೈಪಿಡಿ ಪ್ರಕಾರ ಸಂಭವನೀಯ ಕಾರಣ: Hydraulic seal leak. ಸುರಕ್ಷತೆ: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). ಸ್ಟಾಕ್ ಪರಿಶೀಲಿಸುತ್ತಿದ್ದೇನೆ... SK-250 (S, K, ಎರಡು, ಐದು, ಸೊನ್ನೆ) ಸ್ಟಾಕ್ 0, ಕೊನೆಯ ಎಣಿಕೆ 5 Nov. Hosur Hydraulics (local dealer) ₹18,000ಗೆ 1 ದಿನದಲ್ಲಿ ಕೊಡುತ್ತಾರೆ. ಖರೀದಿ ವಿನಂತಿ ಪ್ರಸ್ತಾಪಿಸಲೇ?
- 🧑‍🔧 haudu
- 🤖 ದೃಢೀಕರಿಸಿ: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, ಎರಡು, ಐದು, ಸೊನ್ನೆ), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). ಸರಿಯೇ — ಹೌದು ಅಥವಾ ಇಲ್ಲ?
- 🧑‍🔧 haudu
- 🤖 ₹18,000 ಮಿತಿಗಿಂತ ಹೆಚ್ಚು — ₹18,000 exceeds the supervisor limit of ₹10,000. Anand Kulkarni (Maintenance Head) ಅವರಿಗೆ ಅನುಮೋದನೆಗೆ ಕಳುಹಿಸಿದ್ದೇನೆ. ನಿರ್ಧಾರ ಬಂದ ತಕ್ಷಣ ಹೇಳುತ್ತೇನೆ.
- ✅ Anand Kulkarni: approve
- 🤖 Anand Kulkarni ಅನುಮೋದಿಸಿದರು. ಖರೀದಿ ವಿನಂತಿ PR-311 ಸಲ್ಲಿಸಲಾಗಿದೆ. ದುರಸ್ತಿ ನಂತರ ಮಷೀನ್ ಚಾಲೂ ಆದಾಗ ಹೇಳಿ.
- 🧑‍🔧 machine chalu aagide
- 🤖 Confirm kijiye: Machine restarted and running. Cause: Hydraulic seal leak. Action: Replace hydraulic seal kit, inspect rod for scoring, top up oil and bleed air. Parts: SK-250 (S, K, do, paanch, zero) x1. Sahi hai — haan ya nahi?
- 🧑‍🔧 haudu
- 🤖 WO-1042 ಮುಚ್ಚಲಾಗಿದೆ. ಕಾರಣ: Hydraulic seal leak. ಭಾಗಗಳು: SK-250 x1 via PR-311. ಡೌನ್‌ಟೈಮ್ 0 min. ಶಿಫ್ಟ್ ಹಸ್ತಾಂತರದಲ್ಲಿ ದಾಖಲಾಗಿದೆ. ಧನ್ಯವಾದ!

### 17. Tamil technician: power press clutch slip, reserve (lakshmi, ta)

- 🧑‍🔧 line 2 power press clutch slip aagudhu, ninnuduchu
- 🤖 Line 2 PP-100 Mechanical Power Press 100T — clutch slipping, machine stopped. வேலை ஆணை WO-1042 திறந்தேன். முந்தைய பராமரிப்பு வரலாற்றைப் பார்க்கட்டுமா?
- 🧑‍🔧 aama
- 🤖 இந்த மெஷினுக்கு பதிவு செய்யப்பட்ட வரலாறு இல்லை. வரலாறு மற்றும் கையேட்டின்படி சாத்தியமான காரணம்: Clutch wear. பாதுகாப்பு: Block the ram before working under the slide. CL-100 (C, L, ஒன்று, பூஜ்யம், பூஜ்யம்) Main Stores · Bin C-03-இல் 1 உள்ளது, கடைசி எண்ணிக்கை 23 Oct. பின்னில் இருக்கிறதா? ஒதுக்கட்டுமா?
- 🧑‍🔧 aama
- 🤖 உறுதிப்படுத்துங்கள்: Reserve Clutch plate (KMP-100) CL-100 (C, L, ஒன்று, பூஜ்யம், பூஜ்யம்), quantity 1, from Main Stores · Bin C-03. சரியா — ஆமா இல்லையா?
- 🧑‍🔧 aama
- 🤖 CL-100 ஒதுக்கப்பட்டது — Main Stores · Bin C-03-இல் எடுத்துக்கொள்ளுங்கள். மெஷின் ஓடியதும் சொல்லுங்கள்.
- 🧑‍🔧 machine odudhu
- 🤖 உறுதிப்படுத்துங்கள்: Machine restarted and running. Cause: Clutch wear. Action: Replace clutch plate and adjust brake. Parts: CL-100 (C, L, ஒன்று, பூஜ்யம், பூஜ்யம்) x1. சரியா — ஆமா இல்லையா?
- 🧑‍🔧 aama
- 🤖 WO-1042 மூடப்பட்டது. காரணம்: Clutch wear. பாகங்கள்: CL-100 x1. நிறுத்த நேரம் 0 min. ஷிஃப்ட் ஒப்படைப்பில் பதிவாகியது. நன்றி!

### 18. Supervisor reports; over-limit escalates to maintenance head (suresh, en)

- 🧑‍🔧 Big press on line 3 stopped, pressure drop
- 🤖 PR-250 Hydraulic Press 250T on Line 3: pressure drop, machine stopped. I opened work order WO-1042. Shall I check the previous maintenance history?
- 🧑‍🔧 yes
- 🤖 Last time, on 14 Oct, the cause was Hydraulic seal leak — Replaced seal kit SK-250, topped up oil, bled air, part SK-250. Based on the history and the manual, the probable cause is Hydraulic seal leak. Safety: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). Checking stock... SK-250 (S, K, two, five, zero) has 0 in stock, last counted 5 Nov. Hosur Hydraulics (local dealer) can supply it for ₹18,000 in 1 days. Shall I propose a purchase request?
- 🧑‍🔧 yes
- 🤖 Please confirm: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, two, five, zero), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). Is that correct — yes or no?
- 🧑‍🔧 yes
- 🤖 ₹18,000 is over the limit — ₹18,000 exceeds the supervisor limit of ₹10,000. I have sent it to Anand Kulkarni (Maintenance Head) for approval and will tell you as soon as they decide.
- ✅ Anand Kulkarni: approve
- 🤖 Approved by Anand Kulkarni. Purchase request PR-311 has been raised. Tell me when the machine is running again after the repair.
- 🧑‍🔧 the machine is running again
- 🤖 Please confirm: Machine restarted and running. Cause: Hydraulic seal leak. Action: Replace hydraulic seal kit, inspect rod for scoring, top up oil and bleed air. Parts: SK-250 (S, K, two, five, zero) x1. Is that correct — yes or no?
- 🧑‍🔧 yes
- 🤖 WO-1042 is closed. Cause: Hydraulic seal leak. Parts: SK-250 x1 via PR-311. Downtime 0 min. It is recorded for the shift handover. Thank you!

### 19. Tamil (native script) report, approval left pending (ravi, ta)

- 🧑‍🔧 லைன் 3 பிரஸ் நின்னுடுச்சு, பிரஷர் டிராப்
- 🤖 Line 3 PR-250 Hydraulic Press 250T — pressure drop, machine stopped. வேலை ஆணை WO-1042 திறந்தேன். முந்தைய பராமரிப்பு வரலாற்றைப் பார்க்கட்டுமா?
- 🧑‍🔧 ஆமா
- 🤖 கடந்த முறை 14 Oct அன்று காரணம் Hydraulic seal leak — Replaced seal kit SK-250, topped up oil, bled air, பாகம் SK-250. வரலாறு மற்றும் கையேட்டின்படி சாத்தியமான காரணம்: Hydraulic seal leak. பாதுகாப்பு: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). ஸ்டாக் சரிபார்க்கிறேன்... SK-250 (S, K, இரண்டு, ஐந்து, பூஜ்யம்) இருப்பு 0, கடைசி எண்ணிக்கை 5 Nov. Hosur Hydraulics (local dealer) ₹18,000க்கு 1 நாளில் தருவார். கொள்முதல் கோரிக்கை முன்மொழியட்டுமா?
- 🧑‍🔧 ஆமா
- 🤖 உறுதிப்படுத்துங்கள்: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, இரண்டு, ஐந்து, பூஜ்யம்), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). சரியா — ஆமா இல்லையா?
- 🧑‍🔧 ஆமா
- 🤖 ₹18,000 வரம்பை மீறுகிறது — ₹18,000 exceeds the supervisor limit of ₹10,000. Anand Kulkarni (Maintenance Head) அவர்களுக்கு ஒப்புதலுக்கு அனுப்பினேன். முடிவு வந்ததும் சொல்கிறேன்.

### 20. Noisy Hinglish with filler words (ravi, hi)

- 🧑‍🔧 arre bhai line 3 ka bada press phir se band ho gaya yaar, pressure drop ho raha
- 🤖 Line 3 ke PR-250 Hydraulic Press 250T mein pressure drop, machine stopped report hua. Work order WO-1042 khol diya. Kya main pichhli maintenance history check karun?
- 🧑‍🔧 haan
- 🤖 Pichhli baar 14 Oct ko Hydraulic seal leak tha — Replaced seal kit SK-250, topped up oil, bled air, part SK-250. History aur manual ke hisaab se probable cause: Hydraulic seal leak. Safety: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). Main stock check kar raha hoon... SK-250 (S, K, do, paanch, zero) stock mein 0 hai, last count 5 Nov. Hosur Hydraulics (local dealer) se ₹18,000 mein milega, 1 din mein. Purchase request propose karun?
- 🧑‍🔧 haan
- 🤖 Confirm kijiye: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, do, paanch, zero), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 ₹18,000 limit se zyada hai — ₹18,000 exceeds the supervisor limit of ₹10,000. Anand Kulkarni (Maintenance Head) ko approval bheja hai. Decision aate hi bataunga.
- ✅ Anand Kulkarni: approve
- 🤖 Approval mil gaya — Anand Kulkarni ne approve kiya. Purchase request PR-311 raise ho gaya. Repair ke baad machine chalu ho to mujhe batayiye.
- 🧑‍🔧 machine chalu ho gayi
- 🤖 Confirm kijiye: Machine restarted and running. Cause: Hydraulic seal leak. Action: Replace hydraulic seal kit, inspect rod for scoring, top up oil and bleed air. Parts: SK-250 (S, K, do, paanch, zero) x1. Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 WO-1042 close ho gaya. Cause: Hydraulic seal leak. Parts: SK-250 x1 via PR-311. Downtime 0 min. Shift handover mein record ho gaya. Dhanyavaad!

### M01-hi. PR-250 pressure drop, 'same as last month', over-limit purchase approved (ravi, hi)

- 🧑‍🔧 Line 3 ka press band, pressure drop. Last month jaisa.
- 🤖 Line 3 ke PR-250 Hydraulic Press 250T mein pressure drop, machine stopped report hua. Work order WO-1042 khol diya. Kya main pichhli maintenance history check karun?
- 🧑‍🔧 haan
- 🤖 Pichhli baar 14 Oct ko Hydraulic seal leak tha — Replaced seal kit SK-250, topped up oil, bled air, part SK-250. History aur manual ke hisaab se probable cause: Hydraulic seal leak. Safety: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). Main stock check kar raha hoon... SK-250 (S, K, do, paanch, zero) stock mein 0 hai, last count 5 Nov. Hosur Hydraulics (local dealer) se ₹18,000 mein milega, 1 din mein. Purchase request propose karun?
- 🧑‍🔧 haan
- 🤖 Confirm kijiye: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, do, paanch, zero), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 ₹18,000 limit se zyada hai — ₹18,000 exceeds the supervisor limit of ₹10,000. Anand Kulkarni (Maintenance Head) ko approval bheja hai. Decision aate hi bataunga.
- ✅ Anand Kulkarni: approve
- 🤖 Approval mil gaya — Anand Kulkarni ne approve kiya. Purchase request PR-311 raise ho gaya. Repair ke baad machine chalu ho to mujhe batayiye.
- 🧑‍🔧 machine chalu ho gayi
- 🤖 Confirm kijiye: Machine restarted and running. Cause: Hydraulic seal leak. Action: Replace hydraulic seal kit, inspect rod for scoring, top up oil and bleed air. Parts: SK-250 (S, K, do, paanch, zero) x1. Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 WO-1042 close ho gaya. Cause: Hydraulic seal leak. Parts: SK-250 x1 via PR-311. Downtime 0 min. Shift handover mein record ho gaya. Dhanyavaad!

### M01-kn. PR-250 pressure drop, 'same as last month', over-limit purchase approved (manjunath, kn)

- 🧑‍🔧 Line 3 press nintide, pressure drop aagide, hoda tingalu haage
- 🤖 Line 3 PR-250 Hydraulic Press 250T — pressure drop, machine stopped. ವರ್ಕ್ ಆರ್ಡರ್ WO-1042 ತೆರೆದಿದ್ದೇನೆ. ಹಿಂದಿನ ನಿರ್ವಹಣಾ ಇತಿಹಾಸ ನೋಡಲೇ?
- 🧑‍🔧 haudu
- 🤖 ಹಿಂದಿನ ಬಾರಿ 14 Oct ರಂದು ಕಾರಣ Hydraulic seal leak — Replaced seal kit SK-250, topped up oil, bled air, ಭಾಗ SK-250. ಇತಿಹಾಸ ಮತ್ತು ಕೈಪಿಡಿ ಪ್ರಕಾರ ಸಂಭವನೀಯ ಕಾರಣ: Hydraulic seal leak. ಸುರಕ್ಷತೆ: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). ಸ್ಟಾಕ್ ಪರಿಶೀಲಿಸುತ್ತಿದ್ದೇನೆ... SK-250 (S, K, ಎರಡು, ಐದು, ಸೊನ್ನೆ) ಸ್ಟಾಕ್ 0, ಕೊನೆಯ ಎಣಿಕೆ 5 Nov. Hosur Hydraulics (local dealer) ₹18,000ಗೆ 1 ದಿನದಲ್ಲಿ ಕೊಡುತ್ತಾರೆ. ಖರೀದಿ ವಿನಂತಿ ಪ್ರಸ್ತಾಪಿಸಲೇ?
- 🧑‍🔧 haudu
- 🤖 ದೃಢೀಕರಿಸಿ: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, ಎರಡು, ಐದು, ಸೊನ್ನೆ), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). ಸರಿಯೇ — ಹೌದು ಅಥವಾ ಇಲ್ಲ?
- 🧑‍🔧 haudu
- 🤖 ₹18,000 ಮಿತಿಗಿಂತ ಹೆಚ್ಚು — ₹18,000 exceeds the supervisor limit of ₹10,000. Anand Kulkarni (Maintenance Head) ಅವರಿಗೆ ಅನುಮೋದನೆಗೆ ಕಳುಹಿಸಿದ್ದೇನೆ. ನಿರ್ಧಾರ ಬಂದ ತಕ್ಷಣ ಹೇಳುತ್ತೇನೆ.
- ✅ Anand Kulkarni: approve
- 🤖 Anand Kulkarni ಅನುಮೋದಿಸಿದರು. ಖರೀದಿ ವಿನಂತಿ PR-311 ಸಲ್ಲಿಸಲಾಗಿದೆ. ದುರಸ್ತಿ ನಂತರ ಮಷೀನ್ ಚಾಲೂ ಆದಾಗ ಹೇಳಿ.
- 🧑‍🔧 machine chalu aagide
- 🤖 Confirm kijiye: Machine restarted and running. Cause: Hydraulic seal leak. Action: Replace hydraulic seal kit, inspect rod for scoring, top up oil and bleed air. Parts: SK-250 (S, K, do, paanch, zero) x1. Sahi hai — haan ya nahi?
- 🧑‍🔧 haudu
- 🤖 WO-1042 ಮುಚ್ಚಲಾಗಿದೆ. ಕಾರಣ: Hydraulic seal leak. ಭಾಗಗಳು: SK-250 x1 via PR-311. ಡೌನ್‌ಟೈಮ್ 0 min. ಶಿಫ್ಟ್ ಹಸ್ತಾಂತರದಲ್ಲಿ ದಾಖಲಾಗಿದೆ. ಧನ್ಯವಾದ!

### M01-ta. PR-250 pressure drop, 'same as last month', over-limit purchase approved (lakshmi, ta)

- 🧑‍🔧 Line 3 press ninnuduchu, pressure drop, pona maasam maadhiri
- 🤖 Line 3 PR-250 Hydraulic Press 250T — pressure drop, machine stopped. வேலை ஆணை WO-1042 திறந்தேன். முந்தைய பராமரிப்பு வரலாற்றைப் பார்க்கட்டுமா?
- 🧑‍🔧 aama
- 🤖 கடந்த முறை 14 Oct அன்று காரணம் Hydraulic seal leak — Replaced seal kit SK-250, topped up oil, bled air, பாகம் SK-250. வரலாறு மற்றும் கையேட்டின்படி சாத்தியமான காரணம்: Hydraulic seal leak. பாதுகாப்பு: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). ஸ்டாக் சரிபார்க்கிறேன்... SK-250 (S, K, இரண்டு, ஐந்து, பூஜ்யம்) இருப்பு 0, கடைசி எண்ணிக்கை 5 Nov. Hosur Hydraulics (local dealer) ₹18,000க்கு 1 நாளில் தருவார். கொள்முதல் கோரிக்கை முன்மொழியட்டுமா?
- 🧑‍🔧 aama
- 🤖 உறுதிப்படுத்துங்கள்: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, இரண்டு, ஐந்து, பூஜ்யம்), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). சரியா — ஆமா இல்லையா?
- 🧑‍🔧 aama
- 🤖 ₹18,000 வரம்பை மீறுகிறது — ₹18,000 exceeds the supervisor limit of ₹10,000. Anand Kulkarni (Maintenance Head) அவர்களுக்கு ஒப்புதலுக்கு அனுப்பினேன். முடிவு வந்ததும் சொல்கிறேன்.
- ✅ Anand Kulkarni: approve
- 🤖 Anand Kulkarni ஒப்புதல் அளித்தார். கொள்முதல் கோரிக்கை PR-311 எழுப்பப்பட்டது. பழுது முடிந்து மெஷின் ஓடியதும் சொல்லுங்கள்.
- 🧑‍🔧 machine odudhu
- 🤖 உறுதிப்படுத்துங்கள்: Machine restarted and running. Cause: Hydraulic seal leak. Action: Replace hydraulic seal kit, inspect rod for scoring, top up oil and bleed air. Parts: SK-250 (S, K, இரண்டு, ஐந்து, பூஜ்யம்) x1. சரியா — ஆமா இல்லையா?
- 🧑‍🔧 aama
- 🤖 WO-1042 மூடப்பட்டது. காரணம்: Hydraulic seal leak. பாகங்கள்: SK-250 x1 via PR-311. நிறுத்த நேரம் 0 min. ஷிஃப்ட் ஒப்படைப்பில் பதிவாகியது. நன்றி!

### M01-te. PR-250 pressure drop, 'same as last month', over-limit purchase approved (venkatesh, te)

- 🧑‍🔧 Line 3 press aagipoyindi, pressure drop, poyina nela laage
- 🤖 Line 3 PR-250 Hydraulic Press 250T — pressure drop, machine stopped. వర్క్ ఆర్డర్ WO-1042 తెరిచాను. గత నిర్వహణ చరిత్ర చూడమంటారా?
- 🧑‍🔧 avunu
- 🤖 గతసారి 14 Oct న కారణం Hydraulic seal leak — Replaced seal kit SK-250, topped up oil, bled air, భాగం SK-250. చరిత్ర మరియు మాన్యువల్ ప్రకారం సంభావ్య కారణం: Hydraulic seal leak. భద్రత: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). స్టాక్ చూస్తున్నాను... SK-250 (S, K, రెండు, ఐదు, సున్నా) స్టాక్ 0, చివరి లెక్కింపు 5 Nov. Hosur Hydraulics (local dealer) ₹18,000కి 1 రోజుల్లో ఇస్తారు. కొనుగోలు అభ్యర్థన ప్రతిపాదించమంటారా?
- 🧑‍🔧 avunu
- 🤖 నిర్ధారించండి: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, రెండు, ఐదు, సున్నా), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). సరైనదేనా — అవును లేదా కాదు?
- 🧑‍🔧 avunu
- 🤖 ₹18,000 పరిమితి కంటే ఎక్కువ — ₹18,000 exceeds the supervisor limit of ₹10,000. Anand Kulkarni (Maintenance Head) గారికి ఆమోదం కోసం పంపాను. నిర్ణయం రాగానే చెబుతాను.
- ✅ Anand Kulkarni: approve
- 🤖 Anand Kulkarni ఆమోదించారు. కొనుగోలు అభ్యర్థన PR-311 పంపబడింది. రిపేర్ తర్వాత మెషిన్ నడిచినప్పుడు చెప్పండి.
- 🧑‍🔧 machine nadustondi
- 🤖 నిర్ధారించండి: Machine restarted and running. Cause: Hydraulic seal leak. Action: Replace hydraulic seal kit, inspect rod for scoring, top up oil and bleed air. Parts: SK-250 (S, K, రెండు, ఐదు, సున్నా) x1. సరైనదేనా — అవును లేదా కాదు?
- 🧑‍🔧 avunu
- 🤖 WO-1042 మూసివేయబడింది. కారణం: Hydraulic seal leak. భాగాలు: SK-250 x1 via PR-311. డౌన్‌టైమ్ 0 min. షిఫ్ట్ హ్యాండోవర్‌లో నమోదైంది. ధన్యవాదాలు!

### M01-en. PR-250 pressure drop, 'same as last month', over-limit purchase approved (joseph, en)

- 🧑‍🔧 The press on line 3 stopped, pressure drop, same as last month
- 🤖 PR-250 Hydraulic Press 250T on Line 3: pressure drop, machine stopped. I opened work order WO-1042. Shall I check the previous maintenance history?
- 🧑‍🔧 yes
- 🤖 Last time, on 14 Oct, the cause was Hydraulic seal leak — Replaced seal kit SK-250, topped up oil, bled air, part SK-250. Based on the history and the manual, the probable cause is Hydraulic seal leak. Safety: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). Checking stock... SK-250 (S, K, two, five, zero) has 0 in stock, last counted 5 Nov. Hosur Hydraulics (local dealer) can supply it for ₹18,000 in 1 days. Shall I propose a purchase request?
- 🧑‍🔧 yes
- 🤖 Please confirm: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, two, five, zero), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). Is that correct — yes or no?
- 🧑‍🔧 yes
- 🤖 ₹18,000 is over the limit — ₹18,000 exceeds the supervisor limit of ₹10,000. I have sent it to Anand Kulkarni (Maintenance Head) for approval and will tell you as soon as they decide.
- ✅ Anand Kulkarni: approve
- 🤖 Approved by Anand Kulkarni. Purchase request PR-311 has been raised. Tell me when the machine is running again after the repair.
- 🧑‍🔧 the machine is running again
- 🤖 Please confirm: Machine restarted and running. Cause: Hydraulic seal leak. Action: Replace hydraulic seal kit, inspect rod for scoring, top up oil and bleed air. Parts: SK-250 (S, K, two, five, zero) x1. Is that correct — yes or no?
- 🧑‍🔧 yes
- 🤖 WO-1042 is closed. Cause: Hydraulic seal leak. Parts: SK-250 x1 via PR-311. Downtime 0 min. It is recorded for the shift handover. Thank you!

### M02-hi. Same fault in the speaker's own script (Devanagari / Kannada / Tamil / Telugu), native yes (ravi, hi)

- 🧑‍🔧 लाइन 3 का प्रेस बंद हो गया, प्रेशर ड्रॉप
- 🤖 Line 3 ke PR-250 Hydraulic Press 250T mein pressure drop, machine stopped report hua. Work order WO-1042 khol diya. Kya main pichhli maintenance history check karun?
- 🧑‍🔧 हाँ
- 🤖 Pichhli baar 14 Oct ko Hydraulic seal leak tha — Replaced seal kit SK-250, topped up oil, bled air, part SK-250. History aur manual ke hisaab se probable cause: Hydraulic seal leak. Safety: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). Main stock check kar raha hoon... SK-250 (S, K, do, paanch, zero) stock mein 0 hai, last count 5 Nov. Hosur Hydraulics (local dealer) se ₹18,000 mein milega, 1 din mein. Purchase request propose karun?
- 🧑‍🔧 हाँ
- 🤖 Confirm kijiye: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, do, paanch, zero), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). Sahi hai — haan ya nahi?
- 🧑‍🔧 हाँ
- 🤖 ₹18,000 limit se zyada hai — ₹18,000 exceeds the supervisor limit of ₹10,000. Anand Kulkarni (Maintenance Head) ko approval bheja hai. Decision aate hi bataunga.
- ✅ Anand Kulkarni: approve
- 🤖 Approval mil gaya — Anand Kulkarni ne approve kiya. Purchase request PR-311 raise ho gaya. Repair ke baad machine chalu ho to mujhe batayiye.
- 🧑‍🔧 मशीन चालू हो गई
- 🤖 Confirm kijiye: Machine restarted and running. Cause: Hydraulic seal leak. Action: Replace hydraulic seal kit, inspect rod for scoring, top up oil and bleed air. Parts: SK-250 (S, K, do, paanch, zero) x1. Sahi hai — haan ya nahi?
- 🧑‍🔧 हाँ
- 🤖 WO-1042 close ho gaya. Cause: Hydraulic seal leak. Parts: SK-250 x1 via PR-311. Downtime 0 min. Shift handover mein record ho gaya. Dhanyavaad!

### M02-kn. Same fault in the speaker's own script (Devanagari / Kannada / Tamil / Telugu), native yes (manjunath, kn)

- 🧑‍🔧 ಲೈನ್ 3 ಪ್ರೆಸ್ ನಿಂತಿದೆ, ಪ್ರೆಶರ್ ಡ್ರಾಪ್ ಆಗಿದೆ
- 🤖 Line 3 PR-250 Hydraulic Press 250T — pressure drop, machine stopped. ವರ್ಕ್ ಆರ್ಡರ್ WO-1042 ತೆರೆದಿದ್ದೇನೆ. ಹಿಂದಿನ ನಿರ್ವಹಣಾ ಇತಿಹಾಸ ನೋಡಲೇ?
- 🧑‍🔧 ಹೌದು
- 🤖 ಹಿಂದಿನ ಬಾರಿ 14 Oct ರಂದು ಕಾರಣ Hydraulic seal leak — Replaced seal kit SK-250, topped up oil, bled air, ಭಾಗ SK-250. ಇತಿಹಾಸ ಮತ್ತು ಕೈಪಿಡಿ ಪ್ರಕಾರ ಸಂಭವನೀಯ ಕಾರಣ: Hydraulic seal leak. ಸುರಕ್ಷತೆ: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). ಸ್ಟಾಕ್ ಪರಿಶೀಲಿಸುತ್ತಿದ್ದೇನೆ... SK-250 (S, K, ಎರಡು, ಐದು, ಸೊನ್ನೆ) ಸ್ಟಾಕ್ 0, ಕೊನೆಯ ಎಣಿಕೆ 5 Nov. Hosur Hydraulics (local dealer) ₹18,000ಗೆ 1 ದಿನದಲ್ಲಿ ಕೊಡುತ್ತಾರೆ. ಖರೀದಿ ವಿನಂತಿ ಪ್ರಸ್ತಾಪಿಸಲೇ?
- 🧑‍🔧 ಹೌದು
- 🤖 ದೃಢೀಕರಿಸಿ: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, ಎರಡು, ಐದು, ಸೊನ್ನೆ), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). ಸರಿಯೇ — ಹೌದು ಅಥವಾ ಇಲ್ಲ?
- 🧑‍🔧 ಹೌದು
- 🤖 ₹18,000 ಮಿತಿಗಿಂತ ಹೆಚ್ಚು — ₹18,000 exceeds the supervisor limit of ₹10,000. Anand Kulkarni (Maintenance Head) ಅವರಿಗೆ ಅನುಮೋದನೆಗೆ ಕಳುಹಿಸಿದ್ದೇನೆ. ನಿರ್ಧಾರ ಬಂದ ತಕ್ಷಣ ಹೇಳುತ್ತೇನೆ.
- ✅ Anand Kulkarni: approve
- 🤖 Anand Kulkarni ಅನುಮೋದಿಸಿದರು. ಖರೀದಿ ವಿನಂತಿ PR-311 ಸಲ್ಲಿಸಲಾಗಿದೆ. ದುರಸ್ತಿ ನಂತರ ಮಷೀನ್ ಚಾಲೂ ಆದಾಗ ಹೇಳಿ.
- 🧑‍🔧 ಮಷೀನ್ ಚಾಲೂ ಆಗಿದೆ
- 🤖 ದೃಢೀಕರಿಸಿ: Machine restarted and running. Cause: Hydraulic seal leak. Action: Replace hydraulic seal kit, inspect rod for scoring, top up oil and bleed air. Parts: SK-250 (S, K, ಎರಡು, ಐದು, ಸೊನ್ನೆ) x1. ಸರಿಯೇ — ಹೌದು ಅಥವಾ ಇಲ್ಲ?
- 🧑‍🔧 ಹೌದು
- 🤖 WO-1042 ಮುಚ್ಚಲಾಗಿದೆ. ಕಾರಣ: Hydraulic seal leak. ಭಾಗಗಳು: SK-250 x1 via PR-311. ಡೌನ್‌ಟೈಮ್ 0 min. ಶಿಫ್ಟ್ ಹಸ್ತಾಂತರದಲ್ಲಿ ದಾಖಲಾಗಿದೆ. ಧನ್ಯವಾದ!

### M02-ta. Same fault in the speaker's own script (Devanagari / Kannada / Tamil / Telugu), native yes (lakshmi, ta)

- 🧑‍🔧 லைன் 3 பிரஸ் நின்னுடுச்சு, பிரஷர் டிராப்
- 🤖 Line 3 PR-250 Hydraulic Press 250T — pressure drop, machine stopped. வேலை ஆணை WO-1042 திறந்தேன். முந்தைய பராமரிப்பு வரலாற்றைப் பார்க்கட்டுமா?
- 🧑‍🔧 ஆமா
- 🤖 கடந்த முறை 14 Oct அன்று காரணம் Hydraulic seal leak — Replaced seal kit SK-250, topped up oil, bled air, பாகம் SK-250. வரலாறு மற்றும் கையேட்டின்படி சாத்தியமான காரணம்: Hydraulic seal leak. பாதுகாப்பு: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). ஸ்டாக் சரிபார்க்கிறேன்... SK-250 (S, K, இரண்டு, ஐந்து, பூஜ்யம்) இருப்பு 0, கடைசி எண்ணிக்கை 5 Nov. Hosur Hydraulics (local dealer) ₹18,000க்கு 1 நாளில் தருவார். கொள்முதல் கோரிக்கை முன்மொழியட்டுமா?
- 🧑‍🔧 ஆமா
- 🤖 உறுதிப்படுத்துங்கள்: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, இரண்டு, ஐந்து, பூஜ்யம்), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). சரியா — ஆமா இல்லையா?
- 🧑‍🔧 ஆமா
- 🤖 ₹18,000 வரம்பை மீறுகிறது — ₹18,000 exceeds the supervisor limit of ₹10,000. Anand Kulkarni (Maintenance Head) அவர்களுக்கு ஒப்புதலுக்கு அனுப்பினேன். முடிவு வந்ததும் சொல்கிறேன்.
- ✅ Anand Kulkarni: approve
- 🤖 Anand Kulkarni ஒப்புதல் அளித்தார். கொள்முதல் கோரிக்கை PR-311 எழுப்பப்பட்டது. பழுது முடிந்து மெஷின் ஓடியதும் சொல்லுங்கள்.
- 🧑‍🔧 மெஷின் ஓடுது
- 🤖 உறுதிப்படுத்துங்கள்: Machine restarted and running. Cause: Hydraulic seal leak. Action: Replace hydraulic seal kit, inspect rod for scoring, top up oil and bleed air. Parts: SK-250 (S, K, இரண்டு, ஐந்து, பூஜ்யம்) x1. சரியா — ஆமா இல்லையா?
- 🧑‍🔧 ஆமா
- 🤖 WO-1042 மூடப்பட்டது. காரணம்: Hydraulic seal leak. பாகங்கள்: SK-250 x1 via PR-311. நிறுத்த நேரம் 0 min. ஷிஃப்ட் ஒப்படைப்பில் பதிவாகியது. நன்றி!

### M02-te. Same fault in the speaker's own script (Devanagari / Kannada / Tamil / Telugu), native yes (venkatesh, te)

- 🧑‍🔧 లైన్ 3 ప్రెస్ ఆగిపోయింది, ప్రెషర్ డ్రాప్
- 🤖 Line 3 PR-250 Hydraulic Press 250T — pressure drop, machine stopped. వర్క్ ఆర్డర్ WO-1042 తెరిచాను. గత నిర్వహణ చరిత్ర చూడమంటారా?
- 🧑‍🔧 అవును
- 🤖 గతసారి 14 Oct న కారణం Hydraulic seal leak — Replaced seal kit SK-250, topped up oil, bled air, భాగం SK-250. చరిత్ర మరియు మాన్యువల్ ప్రకారం సంభావ్య కారణం: Hydraulic seal leak. భద్రత: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). స్టాక్ చూస్తున్నాను... SK-250 (S, K, రెండు, ఐదు, సున్నా) స్టాక్ 0, చివరి లెక్కింపు 5 Nov. Hosur Hydraulics (local dealer) ₹18,000కి 1 రోజుల్లో ఇస్తారు. కొనుగోలు అభ్యర్థన ప్రతిపాదించమంటారా?
- 🧑‍🔧 అవును
- 🤖 నిర్ధారించండి: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, రెండు, ఐదు, సున్నా), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). సరైనదేనా — అవును లేదా కాదు?
- 🧑‍🔧 అవును
- 🤖 ₹18,000 పరిమితి కంటే ఎక్కువ — ₹18,000 exceeds the supervisor limit of ₹10,000. Anand Kulkarni (Maintenance Head) గారికి ఆమోదం కోసం పంపాను. నిర్ణయం రాగానే చెబుతాను.
- ✅ Anand Kulkarni: approve
- 🤖 Anand Kulkarni ఆమోదించారు. కొనుగోలు అభ్యర్థన PR-311 పంపబడింది. రిపేర్ తర్వాత మెషిన్ నడిచినప్పుడు చెప్పండి.
- 🧑‍🔧 మెషిన్ నడుస్తోంది
- 🤖 నిర్ధారించండి: Machine restarted and running. Cause: Hydraulic seal leak. Action: Replace hydraulic seal kit, inspect rod for scoring, top up oil and bleed air. Parts: SK-250 (S, K, రెండు, ఐదు, సున్నా) x1. సరైనదేనా — అవును లేదా కాదు?
- 🧑‍🔧 అవును
- 🤖 WO-1042 మూసివేయబడింది. కారణం: Hydraulic seal leak. భాగాలు: SK-250 x1 via PR-311. డౌన్‌టైమ్ 0 min. షిఫ్ట్ హ్యాండోవర్‌లో నమోదైంది. ధన్యవాదాలు!

### M02-en. Same fault in the speaker's own script (Devanagari / Kannada / Tamil / Telugu), native yes (joseph, en)

- 🧑‍🔧 Line three press is down, pressure drop
- 🤖 PR-250 Hydraulic Press 250T on Line 3: pressure drop, machine stopped. I opened work order WO-1042. Shall I check the previous maintenance history?
- 🧑‍🔧 Yes
- 🤖 Last time, on 14 Oct, the cause was Hydraulic seal leak — Replaced seal kit SK-250, topped up oil, bled air, part SK-250. Based on the history and the manual, the probable cause is Hydraulic seal leak. Safety: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). Checking stock... SK-250 (S, K, two, five, zero) has 0 in stock, last counted 5 Nov. Hosur Hydraulics (local dealer) can supply it for ₹18,000 in 1 days. Shall I propose a purchase request?
- 🧑‍🔧 Yes
- 🤖 Please confirm: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, two, five, zero), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). Is that correct — yes or no?
- 🧑‍🔧 Yes
- 🤖 ₹18,000 is over the limit — ₹18,000 exceeds the supervisor limit of ₹10,000. I have sent it to Anand Kulkarni (Maintenance Head) for approval and will tell you as soon as they decide.
- ✅ Anand Kulkarni: approve
- 🤖 Approved by Anand Kulkarni. Purchase request PR-311 has been raised. Tell me when the machine is running again after the repair.
- 🧑‍🔧 Machine is running
- 🤖 Please confirm: Machine restarted and running. Cause: Hydraulic seal leak. Action: Replace hydraulic seal kit, inspect rod for scoring, top up oil and bleed air. Parts: SK-250 (S, K, two, five, zero) x1. Is that correct — yes or no?
- 🧑‍🔧 Yes
- 🤖 WO-1042 is closed. Cause: Hydraulic seal leak. Parts: SK-250 x1 via PR-311. Downtime 0 min. It is recorded for the shift handover. Thank you!

### M03-hi. Machine named only by its floor alias (bada / dodda / periya / pedda / big press) (ravi, hi)

- 🧑‍🔧 bada press band ho gaya, pressure drop
- 🤖 Line 3 ke PR-250 Hydraulic Press 250T mein pressure drop, machine stopped report hua. Work order WO-1042 khol diya. Kya main pichhli maintenance history check karun?
- 🧑‍🔧 haan
- 🤖 Pichhli baar 14 Oct ko Hydraulic seal leak tha — Replaced seal kit SK-250, topped up oil, bled air, part SK-250. History aur manual ke hisaab se probable cause: Hydraulic seal leak. Safety: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). Main stock check kar raha hoon... SK-250 (S, K, do, paanch, zero) stock mein 0 hai, last count 5 Nov. Hosur Hydraulics (local dealer) se ₹18,000 mein milega, 1 din mein. Purchase request propose karun?
- 🧑‍🔧 haan
- 🤖 Confirm kijiye: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, do, paanch, zero), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 ₹18,000 limit se zyada hai — ₹18,000 exceeds the supervisor limit of ₹10,000. Anand Kulkarni (Maintenance Head) ko approval bheja hai. Decision aate hi bataunga.
- ✅ Anand Kulkarni: approve
- 🤖 Approval mil gaya — Anand Kulkarni ne approve kiya. Purchase request PR-311 raise ho gaya. Repair ke baad machine chalu ho to mujhe batayiye.
- 🧑‍🔧 machine chalu ho gayi
- 🤖 Confirm kijiye: Machine restarted and running. Cause: Hydraulic seal leak. Action: Replace hydraulic seal kit, inspect rod for scoring, top up oil and bleed air. Parts: SK-250 (S, K, do, paanch, zero) x1. Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 WO-1042 close ho gaya. Cause: Hydraulic seal leak. Parts: SK-250 x1 via PR-311. Downtime 0 min. Shift handover mein record ho gaya. Dhanyavaad!

### M03-kn. Machine named only by its floor alias (bada / dodda / periya / pedda / big press) (manjunath, kn)

- 🧑‍🔧 dodda press nintide, pressure drop aagide
- 🤖 Line 3 PR-250 Hydraulic Press 250T — pressure drop, machine stopped. ವರ್ಕ್ ಆರ್ಡರ್ WO-1042 ತೆರೆದಿದ್ದೇನೆ. ಹಿಂದಿನ ನಿರ್ವಹಣಾ ಇತಿಹಾಸ ನೋಡಲೇ?
- 🧑‍🔧 haudu
- 🤖 ಹಿಂದಿನ ಬಾರಿ 14 Oct ರಂದು ಕಾರಣ Hydraulic seal leak — Replaced seal kit SK-250, topped up oil, bled air, ಭಾಗ SK-250. ಇತಿಹಾಸ ಮತ್ತು ಕೈಪಿಡಿ ಪ್ರಕಾರ ಸಂಭವನೀಯ ಕಾರಣ: Hydraulic seal leak. ಸುರಕ್ಷತೆ: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). ಸ್ಟಾಕ್ ಪರಿಶೀಲಿಸುತ್ತಿದ್ದೇನೆ... SK-250 (S, K, ಎರಡು, ಐದು, ಸೊನ್ನೆ) ಸ್ಟಾಕ್ 0, ಕೊನೆಯ ಎಣಿಕೆ 5 Nov. Hosur Hydraulics (local dealer) ₹18,000ಗೆ 1 ದಿನದಲ್ಲಿ ಕೊಡುತ್ತಾರೆ. ಖರೀದಿ ವಿನಂತಿ ಪ್ರಸ್ತಾಪಿಸಲೇ?
- 🧑‍🔧 haudu
- 🤖 ದೃಢೀಕರಿಸಿ: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, ಎರಡು, ಐದು, ಸೊನ್ನೆ), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). ಸರಿಯೇ — ಹೌದು ಅಥವಾ ಇಲ್ಲ?
- 🧑‍🔧 haudu
- 🤖 ₹18,000 ಮಿತಿಗಿಂತ ಹೆಚ್ಚು — ₹18,000 exceeds the supervisor limit of ₹10,000. Anand Kulkarni (Maintenance Head) ಅವರಿಗೆ ಅನುಮೋದನೆಗೆ ಕಳುಹಿಸಿದ್ದೇನೆ. ನಿರ್ಧಾರ ಬಂದ ತಕ್ಷಣ ಹೇಳುತ್ತೇನೆ.
- ✅ Anand Kulkarni: approve
- 🤖 Anand Kulkarni ಅನುಮೋದಿಸಿದರು. ಖರೀದಿ ವಿನಂತಿ PR-311 ಸಲ್ಲಿಸಲಾಗಿದೆ. ದುರಸ್ತಿ ನಂತರ ಮಷೀನ್ ಚಾಲೂ ಆದಾಗ ಹೇಳಿ.
- 🧑‍🔧 machine chalu aagide
- 🤖 Confirm kijiye: Machine restarted and running. Cause: Hydraulic seal leak. Action: Replace hydraulic seal kit, inspect rod for scoring, top up oil and bleed air. Parts: SK-250 (S, K, do, paanch, zero) x1. Sahi hai — haan ya nahi?
- 🧑‍🔧 haudu
- 🤖 WO-1042 ಮುಚ್ಚಲಾಗಿದೆ. ಕಾರಣ: Hydraulic seal leak. ಭಾಗಗಳು: SK-250 x1 via PR-311. ಡೌನ್‌ಟೈಮ್ 0 min. ಶಿಫ್ಟ್ ಹಸ್ತಾಂತರದಲ್ಲಿ ದಾಖಲಾಗಿದೆ. ಧನ್ಯವಾದ!

### M03-ta. Machine named only by its floor alias (bada / dodda / periya / pedda / big press) (lakshmi, ta)

- 🧑‍🔧 periya press ninnuduchu, pressure drop
- 🤖 Line 3 PR-250 Hydraulic Press 250T — pressure drop, machine stopped. வேலை ஆணை WO-1042 திறந்தேன். முந்தைய பராமரிப்பு வரலாற்றைப் பார்க்கட்டுமா?
- 🧑‍🔧 aama
- 🤖 கடந்த முறை 14 Oct அன்று காரணம் Hydraulic seal leak — Replaced seal kit SK-250, topped up oil, bled air, பாகம் SK-250. வரலாறு மற்றும் கையேட்டின்படி சாத்தியமான காரணம்: Hydraulic seal leak. பாதுகாப்பு: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). ஸ்டாக் சரிபார்க்கிறேன்... SK-250 (S, K, இரண்டு, ஐந்து, பூஜ்யம்) இருப்பு 0, கடைசி எண்ணிக்கை 5 Nov. Hosur Hydraulics (local dealer) ₹18,000க்கு 1 நாளில் தருவார். கொள்முதல் கோரிக்கை முன்மொழியட்டுமா?
- 🧑‍🔧 aama
- 🤖 உறுதிப்படுத்துங்கள்: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, இரண்டு, ஐந்து, பூஜ்யம்), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). சரியா — ஆமா இல்லையா?
- 🧑‍🔧 aama
- 🤖 ₹18,000 வரம்பை மீறுகிறது — ₹18,000 exceeds the supervisor limit of ₹10,000. Anand Kulkarni (Maintenance Head) அவர்களுக்கு ஒப்புதலுக்கு அனுப்பினேன். முடிவு வந்ததும் சொல்கிறேன்.
- ✅ Anand Kulkarni: approve
- 🤖 Anand Kulkarni ஒப்புதல் அளித்தார். கொள்முதல் கோரிக்கை PR-311 எழுப்பப்பட்டது. பழுது முடிந்து மெஷின் ஓடியதும் சொல்லுங்கள்.
- 🧑‍🔧 machine odudhu
- 🤖 உறுதிப்படுத்துங்கள்: Machine restarted and running. Cause: Hydraulic seal leak. Action: Replace hydraulic seal kit, inspect rod for scoring, top up oil and bleed air. Parts: SK-250 (S, K, இரண்டு, ஐந்து, பூஜ்யம்) x1. சரியா — ஆமா இல்லையா?
- 🧑‍🔧 aama
- 🤖 WO-1042 மூடப்பட்டது. காரணம்: Hydraulic seal leak. பாகங்கள்: SK-250 x1 via PR-311. நிறுத்த நேரம் 0 min. ஷிஃப்ட் ஒப்படைப்பில் பதிவாகியது. நன்றி!

### M03-te. Machine named only by its floor alias (bada / dodda / periya / pedda / big press) (venkatesh, te)

- 🧑‍🔧 pedda press aagipoyindi, pressure drop
- 🤖 Line 3 PR-250 Hydraulic Press 250T — pressure drop, machine stopped. వర్క్ ఆర్డర్ WO-1042 తెరిచాను. గత నిర్వహణ చరిత్ర చూడమంటారా?
- 🧑‍🔧 avunu
- 🤖 గతసారి 14 Oct న కారణం Hydraulic seal leak — Replaced seal kit SK-250, topped up oil, bled air, భాగం SK-250. చరిత్ర మరియు మాన్యువల్ ప్రకారం సంభావ్య కారణం: Hydraulic seal leak. భద్రత: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). స్టాక్ చూస్తున్నాను... SK-250 (S, K, రెండు, ఐదు, సున్నా) స్టాక్ 0, చివరి లెక్కింపు 5 Nov. Hosur Hydraulics (local dealer) ₹18,000కి 1 రోజుల్లో ఇస్తారు. కొనుగోలు అభ్యర్థన ప్రతిపాదించమంటారా?
- 🧑‍🔧 avunu
- 🤖 నిర్ధారించండి: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, రెండు, ఐదు, సున్నా), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). సరైనదేనా — అవును లేదా కాదు?
- 🧑‍🔧 avunu
- 🤖 ₹18,000 పరిమితి కంటే ఎక్కువ — ₹18,000 exceeds the supervisor limit of ₹10,000. Anand Kulkarni (Maintenance Head) గారికి ఆమోదం కోసం పంపాను. నిర్ణయం రాగానే చెబుతాను.
- ✅ Anand Kulkarni: approve
- 🤖 Anand Kulkarni ఆమోదించారు. కొనుగోలు అభ్యర్థన PR-311 పంపబడింది. రిపేర్ తర్వాత మెషిన్ నడిచినప్పుడు చెప్పండి.
- 🧑‍🔧 machine nadustondi
- 🤖 నిర్ధారించండి: Machine restarted and running. Cause: Hydraulic seal leak. Action: Replace hydraulic seal kit, inspect rod for scoring, top up oil and bleed air. Parts: SK-250 (S, K, రెండు, ఐదు, సున్నా) x1. సరైనదేనా — అవును లేదా కాదు?
- 🧑‍🔧 avunu
- 🤖 WO-1042 మూసివేయబడింది. కారణం: Hydraulic seal leak. భాగాలు: SK-250 x1 via PR-311. డౌన్‌టైమ్ 0 min. షిఫ్ట్ హ్యాండోవర్‌లో నమోదైంది. ధన్యవాదాలు!

### M03-en. Machine named only by its floor alias (bada / dodda / periya / pedda / big press) (joseph, en)

- 🧑‍🔧 the big press stopped, pressure drop
- 🤖 PR-250 Hydraulic Press 250T on Line 3: pressure drop, machine stopped. I opened work order WO-1042. Shall I check the previous maintenance history?
- 🧑‍🔧 yes
- 🤖 Last time, on 14 Oct, the cause was Hydraulic seal leak — Replaced seal kit SK-250, topped up oil, bled air, part SK-250. Based on the history and the manual, the probable cause is Hydraulic seal leak. Safety: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). Checking stock... SK-250 (S, K, two, five, zero) has 0 in stock, last counted 5 Nov. Hosur Hydraulics (local dealer) can supply it for ₹18,000 in 1 days. Shall I propose a purchase request?
- 🧑‍🔧 yes
- 🤖 Please confirm: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, two, five, zero), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). Is that correct — yes or no?
- 🧑‍🔧 yes
- 🤖 ₹18,000 is over the limit — ₹18,000 exceeds the supervisor limit of ₹10,000. I have sent it to Anand Kulkarni (Maintenance Head) for approval and will tell you as soon as they decide.
- ✅ Anand Kulkarni: approve
- 🤖 Approved by Anand Kulkarni. Purchase request PR-311 has been raised. Tell me when the machine is running again after the repair.
- 🧑‍🔧 the machine is running again
- 🤖 Please confirm: Machine restarted and running. Cause: Hydraulic seal leak. Action: Replace hydraulic seal kit, inspect rod for scoring, top up oil and bleed air. Parts: SK-250 (S, K, two, five, zero) x1. Is that correct — yes or no?
- 🧑‍🔧 yes
- 🤖 WO-1042 is closed. Cause: Hydraulic seal leak. Parts: SK-250 x1 via PR-311. Downtime 0 min. It is recorded for the shift handover. Thank you!

### M04-hi. CNC-07 coolant pump, within the line supervisor's limit (ravi, hi)

- 🧑‍🔧 line 1 lathe mein coolant nahi aa raha, band hai
- 🤖 Line 1 ke CNC-07 CNC Turning Centre mein coolant problem, machine stopped report hua. Work order WO-1042 khol diya. Kya main pichhli maintenance history check karun?
- 🧑‍🔧 haan
- 🤖 Pichhli baar 20 Oct ko Coolant pump failure tha — Replaced coolant pump CP-07, part CP-07. History aur manual ke hisaab se probable cause: Coolant pump failure. Safety: - Main stock check kar raha hoon... CP-07 (C, P, zero, saat) stock mein 0 hai, last count 5 Nov. LMW service (OEM spares) se ₹6,500 mein milega, 4 din mein. Purchase request propose karun?
- 🧑‍🔧 haan
- 🤖 Confirm kijiye: Purchase request: Coolant pump 0.37 kW CP-07 (C, P, zero, saat), quantity 1, from LMW service (OEM spares), amount ₹6,500. Needs approval from Kavya Rao (Supervisor). Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 ₹6,500 limit se zyada hai — ₹6,500 exceeds Ravi Kumar's limit of ₹0. Kavya Rao (Supervisor) ko approval bheja hai. Decision aate hi bataunga.
- ✅ Kavya Rao: approve
- 🤖 Approval mil gaya — Kavya Rao ne approve kiya. Purchase request PR-311 raise ho gaya. Repair ke baad machine chalu ho to mujhe batayiye.
- 🧑‍🔧 machine chalu ho gayi
- 🤖 Confirm kijiye: Machine restarted and running. Cause: Coolant pump failure. Action: Replace coolant pump. Parts: CP-07 (C, P, zero, saat) x1. Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 WO-1042 close ho gaya. Cause: Coolant pump failure. Parts: CP-07 x1 via PR-311. Downtime 0 min. Shift handover mein record ho gaya. Dhanyavaad!

### M04-kn. CNC-07 coolant pump, within the line supervisor's limit (manjunath, kn)

- 🧑‍🔧 line 1 lathe coolant baruttilla, nintide
- 🤖 Line 1 CNC-07 CNC Turning Centre — coolant problem, machine stopped. ವರ್ಕ್ ಆರ್ಡರ್ WO-1042 ತೆರೆದಿದ್ದೇನೆ. ಹಿಂದಿನ ನಿರ್ವಹಣಾ ಇತಿಹಾಸ ನೋಡಲೇ?
- 🧑‍🔧 haudu
- 🤖 ಹಿಂದಿನ ಬಾರಿ 20 Oct ರಂದು ಕಾರಣ Coolant pump failure — Replaced coolant pump CP-07, ಭಾಗ CP-07. ಇತಿಹಾಸ ಮತ್ತು ಕೈಪಿಡಿ ಪ್ರಕಾರ ಸಂಭವನೀಯ ಕಾರಣ: Coolant pump failure. ಸುರಕ್ಷತೆ: - ಸ್ಟಾಕ್ ಪರಿಶೀಲಿಸುತ್ತಿದ್ದೇನೆ... CP-07 (C, P, ಸೊನ್ನೆ, ಏಳು) ಸ್ಟಾಕ್ 0, ಕೊನೆಯ ಎಣಿಕೆ 5 Nov. LMW service (OEM spares) ₹6,500ಗೆ 4 ದಿನದಲ್ಲಿ ಕೊಡುತ್ತಾರೆ. ಖರೀದಿ ವಿನಂತಿ ಪ್ರಸ್ತಾಪಿಸಲೇ?
- 🧑‍🔧 haudu
- 🤖 ದೃಢೀಕರಿಸಿ: Purchase request: Coolant pump 0.37 kW CP-07 (C, P, ಸೊನ್ನೆ, ಏಳು), quantity 1, from LMW service (OEM spares), amount ₹6,500. Needs approval from Kavya Rao (Supervisor). ಸರಿಯೇ — ಹೌದು ಅಥವಾ ಇಲ್ಲ?
- 🧑‍🔧 haudu
- 🤖 ₹6,500 ಮಿತಿಗಿಂತ ಹೆಚ್ಚು — ₹6,500 exceeds Manjunath Gowda's limit of ₹0. Kavya Rao (Supervisor) ಅವರಿಗೆ ಅನುಮೋದನೆಗೆ ಕಳುಹಿಸಿದ್ದೇನೆ. ನಿರ್ಧಾರ ಬಂದ ತಕ್ಷಣ ಹೇಳುತ್ತೇನೆ.
- ✅ Kavya Rao: approve
- 🤖 Kavya Rao ಅನುಮೋದಿಸಿದರು. ಖರೀದಿ ವಿನಂತಿ PR-311 ಸಲ್ಲಿಸಲಾಗಿದೆ. ದುರಸ್ತಿ ನಂತರ ಮಷೀನ್ ಚಾಲೂ ಆದಾಗ ಹೇಳಿ.
- 🧑‍🔧 machine chalu aagide
- 🤖 Confirm kijiye: Machine restarted and running. Cause: Coolant pump failure. Action: Replace coolant pump. Parts: CP-07 (C, P, zero, saat) x1. Sahi hai — haan ya nahi?
- 🧑‍🔧 haudu
- 🤖 WO-1042 ಮುಚ್ಚಲಾಗಿದೆ. ಕಾರಣ: Coolant pump failure. ಭಾಗಗಳು: CP-07 x1 via PR-311. ಡೌನ್‌ಟೈಮ್ 0 min. ಶಿಫ್ಟ್ ಹಸ್ತಾಂತರದಲ್ಲಿ ದಾಖಲಾಗಿದೆ. ಧನ್ಯವಾದ!

### M04-ta. CNC-07 coolant pump, within the line supervisor's limit (lakshmi, ta)

- 🧑‍🔧 line 1 lathe coolant varala, ninnuduchu
- 🤖 Line 1 CNC-07 CNC Turning Centre — coolant problem, machine stopped. வேலை ஆணை WO-1042 திறந்தேன். முந்தைய பராமரிப்பு வரலாற்றைப் பார்க்கட்டுமா?
- 🧑‍🔧 aama
- 🤖 கடந்த முறை 20 Oct அன்று காரணம் Coolant pump failure — Replaced coolant pump CP-07, பாகம் CP-07. வரலாறு மற்றும் கையேட்டின்படி சாத்தியமான காரணம்: Coolant pump failure. பாதுகாப்பு: - ஸ்டாக் சரிபார்க்கிறேன்... CP-07 (C, P, பூஜ்யம், ஏழு) இருப்பு 0, கடைசி எண்ணிக்கை 5 Nov. LMW service (OEM spares) ₹6,500க்கு 4 நாளில் தருவார். கொள்முதல் கோரிக்கை முன்மொழியட்டுமா?
- 🧑‍🔧 aama
- 🤖 உறுதிப்படுத்துங்கள்: Purchase request: Coolant pump 0.37 kW CP-07 (C, P, பூஜ்யம், ஏழு), quantity 1, from LMW service (OEM spares), amount ₹6,500. Needs approval from Kavya Rao (Supervisor). சரியா — ஆமா இல்லையா?
- 🧑‍🔧 aama
- 🤖 ₹6,500 வரம்பை மீறுகிறது — ₹6,500 exceeds Lakshmi Narayanan's limit of ₹0. Kavya Rao (Supervisor) அவர்களுக்கு ஒப்புதலுக்கு அனுப்பினேன். முடிவு வந்ததும் சொல்கிறேன்.
- ✅ Kavya Rao: approve
- 🤖 Kavya Rao ஒப்புதல் அளித்தார். கொள்முதல் கோரிக்கை PR-311 எழுப்பப்பட்டது. பழுது முடிந்து மெஷின் ஓடியதும் சொல்லுங்கள்.
- 🧑‍🔧 machine odudhu
- 🤖 உறுதிப்படுத்துங்கள்: Machine restarted and running. Cause: Coolant pump failure. Action: Replace coolant pump. Parts: CP-07 (C, P, பூஜ்யம், ஏழு) x1. சரியா — ஆமா இல்லையா?
- 🧑‍🔧 aama
- 🤖 WO-1042 மூடப்பட்டது. காரணம்: Coolant pump failure. பாகங்கள்: CP-07 x1 via PR-311. நிறுத்த நேரம் 0 min. ஷிஃப்ட் ஒப்படைப்பில் பதிவாகியது. நன்றி!

### M04-te. CNC-07 coolant pump, within the line supervisor's limit (venkatesh, te)

- 🧑‍🔧 line 1 lathe lo coolant raavatledu, aagipoyindi
- 🤖 Line 1 CNC-07 CNC Turning Centre — coolant problem, machine stopped. వర్క్ ఆర్డర్ WO-1042 తెరిచాను. గత నిర్వహణ చరిత్ర చూడమంటారా?
- 🧑‍🔧 avunu
- 🤖 గతసారి 20 Oct న కారణం Coolant pump failure — Replaced coolant pump CP-07, భాగం CP-07. చరిత్ర మరియు మాన్యువల్ ప్రకారం సంభావ్య కారణం: Coolant pump failure. భద్రత: - స్టాక్ చూస్తున్నాను... CP-07 (C, P, సున్నా, ఏడు) స్టాక్ 0, చివరి లెక్కింపు 5 Nov. LMW service (OEM spares) ₹6,500కి 4 రోజుల్లో ఇస్తారు. కొనుగోలు అభ్యర్థన ప్రతిపాదించమంటారా?
- 🧑‍🔧 avunu
- 🤖 నిర్ధారించండి: Purchase request: Coolant pump 0.37 kW CP-07 (C, P, సున్నా, ఏడు), quantity 1, from LMW service (OEM spares), amount ₹6,500. Needs approval from Kavya Rao (Supervisor). సరైనదేనా — అవును లేదా కాదు?
- 🧑‍🔧 avunu
- 🤖 ₹6,500 పరిమితి కంటే ఎక్కువ — ₹6,500 exceeds Venkatesh Naidu's limit of ₹0. Kavya Rao (Supervisor) గారికి ఆమోదం కోసం పంపాను. నిర్ణయం రాగానే చెబుతాను.
- ✅ Kavya Rao: approve
- 🤖 Kavya Rao ఆమోదించారు. కొనుగోలు అభ్యర్థన PR-311 పంపబడింది. రిపేర్ తర్వాత మెషిన్ నడిచినప్పుడు చెప్పండి.
- 🧑‍🔧 machine nadustondi
- 🤖 నిర్ధారించండి: Machine restarted and running. Cause: Coolant pump failure. Action: Replace coolant pump. Parts: CP-07 (C, P, సున్నా, ఏడు) x1. సరైనదేనా — అవును లేదా కాదు?
- 🧑‍🔧 avunu
- 🤖 WO-1042 మూసివేయబడింది. కారణం: Coolant pump failure. భాగాలు: CP-07 x1 via PR-311. డౌన్‌టైమ్ 0 min. షిఫ్ట్ హ్యాండోవర్‌లో నమోదైంది. ధన్యవాదాలు!

### M04-en. CNC-07 coolant pump, within the line supervisor's limit (joseph, en)

- 🧑‍🔧 line 1 lathe has no coolant, it stopped
- 🤖 CNC-07 CNC Turning Centre on Line 1: coolant problem, machine stopped. I opened work order WO-1042. Shall I check the previous maintenance history?
- 🧑‍🔧 yes
- 🤖 Last time, on 20 Oct, the cause was Coolant pump failure — Replaced coolant pump CP-07, part CP-07. Based on the history and the manual, the probable cause is Coolant pump failure. Safety: - Checking stock... CP-07 (C, P, zero, seven) has 0 in stock, last counted 5 Nov. LMW service (OEM spares) can supply it for ₹6,500 in 4 days. Shall I propose a purchase request?
- 🧑‍🔧 yes
- 🤖 Please confirm: Purchase request: Coolant pump 0.37 kW CP-07 (C, P, zero, seven), quantity 1, from LMW service (OEM spares), amount ₹6,500. Needs approval from Kavya Rao (Supervisor). Is that correct — yes or no?
- 🧑‍🔧 yes
- 🤖 ₹6,500 is over the limit — ₹6,500 exceeds Joseph D'Souza's limit of ₹0. I have sent it to Kavya Rao (Supervisor) for approval and will tell you as soon as they decide.
- ✅ Kavya Rao: approve
- 🤖 Approved by Kavya Rao. Purchase request PR-311 has been raised. Tell me when the machine is running again after the repair.
- 🧑‍🔧 the machine is running again
- 🤖 Please confirm: Machine restarted and running. Cause: Coolant pump failure. Action: Replace coolant pump. Parts: CP-07 (C, P, zero, seven) x1. Is that correct — yes or no?
- 🧑‍🔧 yes
- 🤖 WO-1042 is closed. Cause: Coolant pump failure. Parts: CP-07 x1 via PR-311. Downtime 0 min. It is recorded for the shift handover. Thank you!

### M05-hi. CV-03 bearing noise and vibration, reserve from stock (ravi, hi)

- 🧑‍🔧 line 3 conveyor mein bahut awaaz aur vibration hai
- 🤖 Line 3 ke CV-03 Press Shop Transfer Conveyor mein abnormal noise, vibration report hua. Work order WO-1042 khol diya. Kya main pichhli maintenance history check karun?
- 🧑‍🔧 haan
- 🤖 Pichhli baar 5 Nov ko Belt worn or slipping tha — Replaced conveyor belt BLT-C30, part BLT-C30. History aur manual ke hisaab se probable cause: Bearing wear. Safety: - BRG-6205 (B, R, G, chheh, do, zero, paanch) Main Stores · Bin A-07 mein 12 available hai, last count 20 Nov. Bin mein hai? Reserve karun?
- 🧑‍🔧 haan
- 🤖 Confirm kijiye: Reserve Deep-groove ball bearing 6205-2RS BRG-6205 (B, R, G, chheh, do, zero, paanch), quantity 2, from Main Stores · Bin A-07. Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 BRG-6205 reserve ho gaya — Main Stores · Bin A-07 se le lijiye. Repair ke baad machine chalu ho to batayiye.
- 🧑‍🔧 machine chalu ho gayi
- 🤖 Confirm kijiye: Machine restarted and running. Cause: Bearing wear. Action: Replace bearing and check alignment / lubrication. Parts: BRG-6205 (B, R, G, chheh, do, zero, paanch) x2. Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 WO-1042 close ho gaya. Cause: Bearing wear. Parts: BRG-6205 x2. Downtime 0 min. Shift handover mein record ho gaya. Dhanyavaad!

### M05-kn. CV-03 bearing noise and vibration, reserve from stock (manjunath, kn)

- 🧑‍🔧 line 3 conveyor tumba noise mattu vibration ide
- 🤖 Line 3 CV-03 Press Shop Transfer Conveyor — abnormal noise, vibration. ವರ್ಕ್ ಆರ್ಡರ್ WO-1042 ತೆರೆದಿದ್ದೇನೆ. ಹಿಂದಿನ ನಿರ್ವಹಣಾ ಇತಿಹಾಸ ನೋಡಲೇ?
- 🧑‍🔧 haudu
- 🤖 ಹಿಂದಿನ ಬಾರಿ 5 Nov ರಂದು ಕಾರಣ Belt worn or slipping — Replaced conveyor belt BLT-C30, ಭಾಗ BLT-C30. ಇತಿಹಾಸ ಮತ್ತು ಕೈಪಿಡಿ ಪ್ರಕಾರ ಸಂಭವನೀಯ ಕಾರಣ: Bearing wear. ಸುರಕ್ಷತೆ: - BRG-6205 (B, R, G, ಆರು, ಎರಡು, ಸೊನ್ನೆ, ಐದು) Main Stores · Bin A-07ನಲ್ಲಿ 12 ಲಭ್ಯ, ಕೊನೆಯ ಎಣಿಕೆ 20 Nov. ಬಿನ್‌ನಲ್ಲಿ ಇದೆಯೇ? ಕಾಯ್ದಿರಿಸಲೇ?
- 🧑‍🔧 haudu
- 🤖 ದೃಢೀಕರಿಸಿ: Reserve Deep-groove ball bearing 6205-2RS BRG-6205 (B, R, G, ಆರು, ಎರಡು, ಸೊನ್ನೆ, ಐದು), quantity 2, from Main Stores · Bin A-07. ಸರಿಯೇ — ಹೌದು ಅಥವಾ ಇಲ್ಲ?
- 🧑‍🔧 haudu
- 🤖 BRG-6205 ಕಾಯ್ದಿರಿಸಲಾಗಿದೆ — Main Stores · Bin A-07ನಿಂದ ತೆಗೆದುಕೊಳ್ಳಿ. ಮಷೀನ್ ಚಾಲೂ ಆದಾಗ ಹೇಳಿ.
- 🧑‍🔧 machine chalu aagide
- 🤖 Confirm kijiye: Machine restarted and running. Cause: Bearing wear. Action: Replace bearing and check alignment / lubrication. Parts: BRG-6205 (B, R, G, chheh, do, zero, paanch) x2. Sahi hai — haan ya nahi?
- 🧑‍🔧 haudu
- 🤖 WO-1042 ಮುಚ್ಚಲಾಗಿದೆ. ಕಾರಣ: Bearing wear. ಭಾಗಗಳು: BRG-6205 x2. ಡೌನ್‌ಟೈಮ್ 0 min. ಶಿಫ್ಟ್ ಹಸ್ತಾಂತರದಲ್ಲಿ ದಾಖಲಾಗಿದೆ. ಧನ್ಯವಾದ!

### M05-ta. CV-03 bearing noise and vibration, reserve from stock (lakshmi, ta)

- 🧑‍🔧 line 3 conveyor la romba noise, vibration irukku
- 🤖 Line 3 CV-03 Press Shop Transfer Conveyor — abnormal noise, vibration. வேலை ஆணை WO-1042 திறந்தேன். முந்தைய பராமரிப்பு வரலாற்றைப் பார்க்கட்டுமா?
- 🧑‍🔧 aama
- 🤖 கடந்த முறை 5 Nov அன்று காரணம் Belt worn or slipping — Replaced conveyor belt BLT-C30, பாகம் BLT-C30. வரலாறு மற்றும் கையேட்டின்படி சாத்தியமான காரணம்: Bearing wear. பாதுகாப்பு: - BRG-6205 (B, R, G, ஆறு, இரண்டு, பூஜ்யம், ஐந்து) Main Stores · Bin A-07-இல் 12 உள்ளது, கடைசி எண்ணிக்கை 20 Nov. பின்னில் இருக்கிறதா? ஒதுக்கட்டுமா?
- 🧑‍🔧 aama
- 🤖 உறுதிப்படுத்துங்கள்: Reserve Deep-groove ball bearing 6205-2RS BRG-6205 (B, R, G, ஆறு, இரண்டு, பூஜ்யம், ஐந்து), quantity 2, from Main Stores · Bin A-07. சரியா — ஆமா இல்லையா?
- 🧑‍🔧 aama
- 🤖 BRG-6205 ஒதுக்கப்பட்டது — Main Stores · Bin A-07-இல் எடுத்துக்கொள்ளுங்கள். மெஷின் ஓடியதும் சொல்லுங்கள்.
- 🧑‍🔧 machine odudhu
- 🤖 உறுதிப்படுத்துங்கள்: Machine restarted and running. Cause: Bearing wear. Action: Replace bearing and check alignment / lubrication. Parts: BRG-6205 (B, R, G, ஆறு, இரண்டு, பூஜ்யம், ஐந்து) x2. சரியா — ஆமா இல்லையா?
- 🧑‍🔧 aama
- 🤖 WO-1042 மூடப்பட்டது. காரணம்: Bearing wear. பாகங்கள்: BRG-6205 x2. நிறுத்த நேரம் 0 min. ஷிஃப்ட் ஒப்படைப்பில் பதிவாகியது. நன்றி!

### M05-te. CV-03 bearing noise and vibration, reserve from stock (venkatesh, te)

- 🧑‍🔧 line 3 conveyor lo chala noise, vibration undi
- 🤖 Line 3 CV-03 Press Shop Transfer Conveyor — abnormal noise, vibration. వర్క్ ఆర్డర్ WO-1042 తెరిచాను. గత నిర్వహణ చరిత్ర చూడమంటారా?
- 🧑‍🔧 avunu
- 🤖 గతసారి 5 Nov న కారణం Belt worn or slipping — Replaced conveyor belt BLT-C30, భాగం BLT-C30. చరిత్ర మరియు మాన్యువల్ ప్రకారం సంభావ్య కారణం: Bearing wear. భద్రత: - BRG-6205 (B, R, G, ఆరు, రెండు, సున్నా, ఐదు) Main Stores · Bin A-07లో 12 అందుబాటులో ఉంది, చివరి లెక్కింపు 20 Nov. బిన్‌లో ఉందా? రిజర్వ్ చేయమంటారా?
- 🧑‍🔧 avunu
- 🤖 నిర్ధారించండి: Reserve Deep-groove ball bearing 6205-2RS BRG-6205 (B, R, G, ఆరు, రెండు, సున్నా, ఐదు), quantity 2, from Main Stores · Bin A-07. సరైనదేనా — అవును లేదా కాదు?
- 🧑‍🔧 avunu
- 🤖 BRG-6205 రిజర్వ్ అయింది — Main Stores · Bin A-07 నుండి తీసుకోండి. మెషిన్ నడిచినప్పుడు చెప్పండి.
- 🧑‍🔧 machine nadustondi
- 🤖 నిర్ధారించండి: Machine restarted and running. Cause: Bearing wear. Action: Replace bearing and check alignment / lubrication. Parts: BRG-6205 (B, R, G, ఆరు, రెండు, సున్నా, ఐదు) x2. సరైనదేనా — అవును లేదా కాదు?
- 🧑‍🔧 avunu
- 🤖 WO-1042 మూసివేయబడింది. కారణం: Bearing wear. భాగాలు: BRG-6205 x2. డౌన్‌టైమ్ 0 min. షిఫ్ట్ హ్యాండోవర్‌లో నమోదైంది. ధన్యవాదాలు!

### M05-en. CV-03 bearing noise and vibration, reserve from stock (joseph, en)

- 🧑‍🔧 line 3 conveyor is making loud noise and vibration
- 🤖 CV-03 Press Shop Transfer Conveyor on Line 3: abnormal noise, vibration. I opened work order WO-1042. Shall I check the previous maintenance history?
- 🧑‍🔧 yes
- 🤖 Last time, on 5 Nov, the cause was Belt worn or slipping — Replaced conveyor belt BLT-C30, part BLT-C30. Based on the history and the manual, the probable cause is Bearing wear. Safety: - BRG-6205 (B, R, G, six, two, zero, five): 12 available at Main Stores · Bin A-07, last counted 20 Nov. Is it in the bin? Shall I reserve it?
- 🧑‍🔧 yes
- 🤖 Please confirm: Reserve Deep-groove ball bearing 6205-2RS BRG-6205 (B, R, G, six, two, zero, five), quantity 2, from Main Stores · Bin A-07. Is that correct — yes or no?
- 🧑‍🔧 yes
- 🤖 BRG-6205 is reserved — collect it from Main Stores · Bin A-07. Tell me when the machine is running again.
- 🧑‍🔧 the machine is running again
- 🤖 Please confirm: Machine restarted and running. Cause: Bearing wear. Action: Replace bearing and check alignment / lubrication. Parts: BRG-6205 (B, R, G, six, two, zero, five) x2. Is that correct — yes or no?
- 🧑‍🔧 yes
- 🤖 WO-1042 is closed. Cause: Bearing wear. Parts: BRG-6205 x2. Downtime 0 min. It is recorded for the shift handover. Thank you!

### M06-hi. CV-03 belt slipping, reserve (ravi, hi)

- 🧑‍🔧 line 3 conveyor belt slip ho raha hai, band hai
- 🤖 Line 3 ke CV-03 Press Shop Transfer Conveyor mein belt slipping, machine stopped report hua. Work order WO-1042 khol diya. Kya main pichhli maintenance history check karun?
- 🧑‍🔧 haan
- 🤖 Pichhli baar 5 Nov ko Belt worn or slipping tha — Replaced conveyor belt BLT-C30, part BLT-C30. History aur manual ke hisaab se probable cause: Belt worn or slipping. Safety: Isolate the drive before touching the belt. BLT-C30 (B, L, T, C, teen, zero) Main Stores · Rack R-2 mein 1 available hai, last count 23 Oct. Bin mein hai? Reserve karun?
- 🧑‍🔧 haan
- 🤖 Confirm kijiye: Reserve Conveyor belt 300 mm (BC-30) BLT-C30 (B, L, T, C, teen, zero), quantity 1, from Main Stores · Rack R-2. Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 BLT-C30 reserve ho gaya — Main Stores · Rack R-2 se le lijiye. Repair ke baad machine chalu ho to batayiye.
- 🧑‍🔧 machine chalu ho gayi
- 🤖 Confirm kijiye: Machine restarted and running. Cause: Belt worn or slipping. Action: Replace belt and re-tension. Parts: BLT-C30 (B, L, T, C, teen, zero) x1. Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 WO-1042 close ho gaya. Cause: Belt worn or slipping. Parts: BLT-C30 x1. Downtime 0 min. Shift handover mein record ho gaya. Dhanyavaad!

### M06-kn. CV-03 belt slipping, reserve (manjunath, kn)

- 🧑‍🔧 line 3 conveyor belt slip aagtide, nintide
- 🤖 Line 3 CV-03 Press Shop Transfer Conveyor — belt slipping, machine stopped. ವರ್ಕ್ ಆರ್ಡರ್ WO-1042 ತೆರೆದಿದ್ದೇನೆ. ಹಿಂದಿನ ನಿರ್ವಹಣಾ ಇತಿಹಾಸ ನೋಡಲೇ?
- 🧑‍🔧 haudu
- 🤖 ಹಿಂದಿನ ಬಾರಿ 5 Nov ರಂದು ಕಾರಣ Belt worn or slipping — Replaced conveyor belt BLT-C30, ಭಾಗ BLT-C30. ಇತಿಹಾಸ ಮತ್ತು ಕೈಪಿಡಿ ಪ್ರಕಾರ ಸಂಭವನೀಯ ಕಾರಣ: Belt worn or slipping. ಸುರಕ್ಷತೆ: Isolate the drive before touching the belt. BLT-C30 (B, L, T, C, ಮೂರು, ಸೊನ್ನೆ) Main Stores · Rack R-2ನಲ್ಲಿ 1 ಲಭ್ಯ, ಕೊನೆಯ ಎಣಿಕೆ 23 Oct. ಬಿನ್‌ನಲ್ಲಿ ಇದೆಯೇ? ಕಾಯ್ದಿರಿಸಲೇ?
- 🧑‍🔧 haudu
- 🤖 ದೃಢೀಕರಿಸಿ: Reserve Conveyor belt 300 mm (BC-30) BLT-C30 (B, L, T, C, ಮೂರು, ಸೊನ್ನೆ), quantity 1, from Main Stores · Rack R-2. ಸರಿಯೇ — ಹೌದು ಅಥವಾ ಇಲ್ಲ?
- 🧑‍🔧 haudu
- 🤖 BLT-C30 ಕಾಯ್ದಿರಿಸಲಾಗಿದೆ — Main Stores · Rack R-2ನಿಂದ ತೆಗೆದುಕೊಳ್ಳಿ. ಮಷೀನ್ ಚಾಲೂ ಆದಾಗ ಹೇಳಿ.
- 🧑‍🔧 machine chalu aagide
- 🤖 Confirm kijiye: Machine restarted and running. Cause: Belt worn or slipping. Action: Replace belt and re-tension. Parts: BLT-C30 (B, L, T, C, teen, zero) x1. Sahi hai — haan ya nahi?
- 🧑‍🔧 haudu
- 🤖 WO-1042 ಮುಚ್ಚಲಾಗಿದೆ. ಕಾರಣ: Belt worn or slipping. ಭಾಗಗಳು: BLT-C30 x1. ಡೌನ್‌ಟೈಮ್ 0 min. ಶಿಫ್ಟ್ ಹಸ್ತಾಂತರದಲ್ಲಿ ದಾಖಲಾಗಿದೆ. ಧನ್ಯವಾದ!

### M06-ta. CV-03 belt slipping, reserve (lakshmi, ta)

- 🧑‍🔧 line 3 conveyor belt slip aagudhu, ninnuduchu
- 🤖 Line 3 CV-03 Press Shop Transfer Conveyor — belt slipping, machine stopped. வேலை ஆணை WO-1042 திறந்தேன். முந்தைய பராமரிப்பு வரலாற்றைப் பார்க்கட்டுமா?
- 🧑‍🔧 aama
- 🤖 கடந்த முறை 5 Nov அன்று காரணம் Belt worn or slipping — Replaced conveyor belt BLT-C30, பாகம் BLT-C30. வரலாறு மற்றும் கையேட்டின்படி சாத்தியமான காரணம்: Belt worn or slipping. பாதுகாப்பு: Isolate the drive before touching the belt. BLT-C30 (B, L, T, C, மூன்று, பூஜ்யம்) Main Stores · Rack R-2-இல் 1 உள்ளது, கடைசி எண்ணிக்கை 23 Oct. பின்னில் இருக்கிறதா? ஒதுக்கட்டுமா?
- 🧑‍🔧 aama
- 🤖 உறுதிப்படுத்துங்கள்: Reserve Conveyor belt 300 mm (BC-30) BLT-C30 (B, L, T, C, மூன்று, பூஜ்யம்), quantity 1, from Main Stores · Rack R-2. சரியா — ஆமா இல்லையா?
- 🧑‍🔧 aama
- 🤖 BLT-C30 ஒதுக்கப்பட்டது — Main Stores · Rack R-2-இல் எடுத்துக்கொள்ளுங்கள். மெஷின் ஓடியதும் சொல்லுங்கள்.
- 🧑‍🔧 machine odudhu
- 🤖 உறுதிப்படுத்துங்கள்: Machine restarted and running. Cause: Belt worn or slipping. Action: Replace belt and re-tension. Parts: BLT-C30 (B, L, T, C, மூன்று, பூஜ்யம்) x1. சரியா — ஆமா இல்லையா?
- 🧑‍🔧 aama
- 🤖 WO-1042 மூடப்பட்டது. காரணம்: Belt worn or slipping. பாகங்கள்: BLT-C30 x1. நிறுத்த நேரம் 0 min. ஷிஃப்ட் ஒப்படைப்பில் பதிவாகியது. நன்றி!

### M06-te. CV-03 belt slipping, reserve (venkatesh, te)

- 🧑‍🔧 line 3 conveyor belt slip avutondi, aagipoyindi
- 🤖 Line 3 CV-03 Press Shop Transfer Conveyor — belt slipping, machine stopped. వర్క్ ఆర్డర్ WO-1042 తెరిచాను. గత నిర్వహణ చరిత్ర చూడమంటారా?
- 🧑‍🔧 avunu
- 🤖 గతసారి 5 Nov న కారణం Belt worn or slipping — Replaced conveyor belt BLT-C30, భాగం BLT-C30. చరిత్ర మరియు మాన్యువల్ ప్రకారం సంభావ్య కారణం: Belt worn or slipping. భద్రత: Isolate the drive before touching the belt. BLT-C30 (B, L, T, C, మూడు, సున్నా) Main Stores · Rack R-2లో 1 అందుబాటులో ఉంది, చివరి లెక్కింపు 23 Oct. బిన్‌లో ఉందా? రిజర్వ్ చేయమంటారా?
- 🧑‍🔧 avunu
- 🤖 నిర్ధారించండి: Reserve Conveyor belt 300 mm (BC-30) BLT-C30 (B, L, T, C, మూడు, సున్నా), quantity 1, from Main Stores · Rack R-2. సరైనదేనా — అవును లేదా కాదు?
- 🧑‍🔧 avunu
- 🤖 BLT-C30 రిజర్వ్ అయింది — Main Stores · Rack R-2 నుండి తీసుకోండి. మెషిన్ నడిచినప్పుడు చెప్పండి.
- 🧑‍🔧 machine nadustondi
- 🤖 నిర్ధారించండి: Machine restarted and running. Cause: Belt worn or slipping. Action: Replace belt and re-tension. Parts: BLT-C30 (B, L, T, C, మూడు, సున్నా) x1. సరైనదేనా — అవును లేదా కాదు?
- 🧑‍🔧 avunu
- 🤖 WO-1042 మూసివేయబడింది. కారణం: Belt worn or slipping. భాగాలు: BLT-C30 x1. డౌన్‌టైమ్ 0 min. షిఫ్ట్ హ్యాండోవర్‌లో నమోదైంది. ధన్యవాదాలు!

### M06-en. CV-03 belt slipping, reserve (joseph, en)

- 🧑‍🔧 line 3 conveyor belt is slipping, it stopped
- 🤖 CV-03 Press Shop Transfer Conveyor on Line 3: slipping, machine stopped. I opened work order WO-1042. Shall I check the previous maintenance history?
- 🧑‍🔧 yes
- 🤖 Last time, on 5 Nov, the cause was Belt worn or slipping — Replaced conveyor belt BLT-C30, part BLT-C30. Based on the history and the manual, the probable cause is Belt worn or slipping. Safety: Isolate the drive before touching the belt. BLT-C30 (B, L, T, C, three, zero): 1 available at Main Stores · Rack R-2, last counted 23 Oct. Is it in the bin? Shall I reserve it?
- 🧑‍🔧 yes
- 🤖 Please confirm: Reserve Conveyor belt 300 mm (BC-30) BLT-C30 (B, L, T, C, three, zero), quantity 1, from Main Stores · Rack R-2. Is that correct — yes or no?
- 🧑‍🔧 yes
- 🤖 BLT-C30 is reserved — collect it from Main Stores · Rack R-2. Tell me when the machine is running again.
- 🧑‍🔧 the machine is running again
- 🤖 Please confirm: Machine restarted and running. Cause: Belt worn or slipping. Action: Replace belt and re-tension. Parts: BLT-C30 (B, L, T, C, three, zero) x1. Is that correct — yes or no?
- 🧑‍🔧 yes
- 🤖 WO-1042 is closed. Cause: Belt worn or slipping. Parts: BLT-C30 x1. Downtime 0 min. It is recorded for the shift handover. Thank you!

### M07-hi. AC-12 compressor low air pressure, reserve (ravi, hi)

- 🧑‍🔧 compressor mein air pressure low hai
- 🤖 Line 4 ke AC-12 Screw Air Compressor 37 kW mein low pressure report hua. Work order WO-1042 khol diya. Kya main pichhli maintenance history check karun?
- 🧑‍🔧 haan
- 🤖 Pichhli baar 15 Nov ko Clogged air filter tha — Replaced air filter AF-12, part AF-12. History aur manual ke hisaab se probable cause: Clogged air filter. Safety: - AF-12 (A, F, ek, do) Utility Store · Shelf 3 mein 3 available hai, last count 23 Nov. Bin mein hai? Reserve karun?
- 🧑‍🔧 haan
- 🤖 Confirm kijiye: Reserve Compressor air filter element AF-12 (A, F, ek, do), quantity 1, from Utility Store · Shelf 3. Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 AF-12 reserve ho gaya — Utility Store · Shelf 3 se le lijiye. Repair ke baad machine chalu ho to batayiye.
- 🧑‍🔧 machine chalu ho gayi
- 🤖 Confirm kijiye: Machine restarted and running. Cause: Clogged air filter. Action: Replace air filter element. Parts: AF-12 (A, F, ek, do) x1. Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 WO-1042 close ho gaya. Cause: Clogged air filter. Parts: AF-12 x1. Downtime 0 min. Shift handover mein record ho gaya. Dhanyavaad!

### M07-kn. AC-12 compressor low air pressure, reserve (manjunath, kn)

- 🧑‍🔧 compressor air pressure low ide
- 🤖 Line 4 AC-12 Screw Air Compressor 37 kW — low pressure. ವರ್ಕ್ ಆರ್ಡರ್ WO-1042 ತೆರೆದಿದ್ದೇನೆ. ಹಿಂದಿನ ನಿರ್ವಹಣಾ ಇತಿಹಾಸ ನೋಡಲೇ?
- 🧑‍🔧 haudu
- 🤖 ಹಿಂದಿನ ಬಾರಿ 15 Nov ರಂದು ಕಾರಣ Clogged air filter — Replaced air filter AF-12, ಭಾಗ AF-12. ಇತಿಹಾಸ ಮತ್ತು ಕೈಪಿಡಿ ಪ್ರಕಾರ ಸಂಭವನೀಯ ಕಾರಣ: Clogged air filter. ಸುರಕ್ಷತೆ: - AF-12 (A, F, ಒಂದು, ಎರಡು) Utility Store · Shelf 3ನಲ್ಲಿ 3 ಲಭ್ಯ, ಕೊನೆಯ ಎಣಿಕೆ 23 Nov. ಬಿನ್‌ನಲ್ಲಿ ಇದೆಯೇ? ಕಾಯ್ದಿರಿಸಲೇ?
- 🧑‍🔧 haudu
- 🤖 ದೃಢೀಕರಿಸಿ: Reserve Compressor air filter element AF-12 (A, F, ಒಂದು, ಎರಡು), quantity 1, from Utility Store · Shelf 3. ಸರಿಯೇ — ಹೌದು ಅಥವಾ ಇಲ್ಲ?
- 🧑‍🔧 haudu
- 🤖 AF-12 ಕಾಯ್ದಿರಿಸಲಾಗಿದೆ — Utility Store · Shelf 3ನಿಂದ ತೆಗೆದುಕೊಳ್ಳಿ. ಮಷೀನ್ ಚಾಲೂ ಆದಾಗ ಹೇಳಿ.
- 🧑‍🔧 machine chalu aagide
- 🤖 Confirm kijiye: Machine restarted and running. Cause: Clogged air filter. Action: Replace air filter element. Parts: AF-12 (A, F, ek, do) x1. Sahi hai — haan ya nahi?
- 🧑‍🔧 haudu
- 🤖 WO-1042 ಮುಚ್ಚಲಾಗಿದೆ. ಕಾರಣ: Clogged air filter. ಭಾಗಗಳು: AF-12 x1. ಡೌನ್‌ಟೈಮ್ 0 min. ಶಿಫ್ಟ್ ಹಸ್ತಾಂತರದಲ್ಲಿ ದಾಖಲಾಗಿದೆ. ಧನ್ಯವಾದ!

### M07-ta. AC-12 compressor low air pressure, reserve (lakshmi, ta)

- 🧑‍🔧 compressor la air pressure low ah irukku
- 🤖 Line 4 AC-12 Screw Air Compressor 37 kW — low pressure. வேலை ஆணை WO-1042 திறந்தேன். முந்தைய பராமரிப்பு வரலாற்றைப் பார்க்கட்டுமா?
- 🧑‍🔧 aama
- 🤖 கடந்த முறை 15 Nov அன்று காரணம் Clogged air filter — Replaced air filter AF-12, பாகம் AF-12. வரலாறு மற்றும் கையேட்டின்படி சாத்தியமான காரணம்: Clogged air filter. பாதுகாப்பு: - AF-12 (A, F, ஒன்று, இரண்டு) Utility Store · Shelf 3-இல் 3 உள்ளது, கடைசி எண்ணிக்கை 23 Nov. பின்னில் இருக்கிறதா? ஒதுக்கட்டுமா?
- 🧑‍🔧 aama
- 🤖 உறுதிப்படுத்துங்கள்: Reserve Compressor air filter element AF-12 (A, F, ஒன்று, இரண்டு), quantity 1, from Utility Store · Shelf 3. சரியா — ஆமா இல்லையா?
- 🧑‍🔧 aama
- 🤖 AF-12 ஒதுக்கப்பட்டது — Utility Store · Shelf 3-இல் எடுத்துக்கொள்ளுங்கள். மெஷின் ஓடியதும் சொல்லுங்கள்.
- 🧑‍🔧 machine odudhu
- 🤖 உறுதிப்படுத்துங்கள்: Machine restarted and running. Cause: Clogged air filter. Action: Replace air filter element. Parts: AF-12 (A, F, ஒன்று, இரண்டு) x1. சரியா — ஆமா இல்லையா?
- 🧑‍🔧 aama
- 🤖 WO-1042 மூடப்பட்டது. காரணம்: Clogged air filter. பாகங்கள்: AF-12 x1. நிறுத்த நேரம் 0 min. ஷிஃப்ட் ஒப்படைப்பில் பதிவாகியது. நன்றி!

### M07-te. AC-12 compressor low air pressure, reserve (venkatesh, te)

- 🧑‍🔧 compressor lo air pressure low ga undi
- 🤖 Line 4 AC-12 Screw Air Compressor 37 kW — low pressure. వర్క్ ఆర్డర్ WO-1042 తెరిచాను. గత నిర్వహణ చరిత్ర చూడమంటారా?
- 🧑‍🔧 avunu
- 🤖 గతసారి 15 Nov న కారణం Clogged air filter — Replaced air filter AF-12, భాగం AF-12. చరిత్ర మరియు మాన్యువల్ ప్రకారం సంభావ్య కారణం: Clogged air filter. భద్రత: - AF-12 (A, F, ఒకటి, రెండు) Utility Store · Shelf 3లో 3 అందుబాటులో ఉంది, చివరి లెక్కింపు 23 Nov. బిన్‌లో ఉందా? రిజర్వ్ చేయమంటారా?
- 🧑‍🔧 avunu
- 🤖 నిర్ధారించండి: Reserve Compressor air filter element AF-12 (A, F, ఒకటి, రెండు), quantity 1, from Utility Store · Shelf 3. సరైనదేనా — అవును లేదా కాదు?
- 🧑‍🔧 avunu
- 🤖 AF-12 రిజర్వ్ అయింది — Utility Store · Shelf 3 నుండి తీసుకోండి. మెషిన్ నడిచినప్పుడు చెప్పండి.
- 🧑‍🔧 machine nadustondi
- 🤖 నిర్ధారించండి: Machine restarted and running. Cause: Clogged air filter. Action: Replace air filter element. Parts: AF-12 (A, F, ఒకటి, రెండు) x1. సరైనదేనా — అవును లేదా కాదు?
- 🧑‍🔧 avunu
- 🤖 WO-1042 మూసివేయబడింది. కారణం: Clogged air filter. భాగాలు: AF-12 x1. డౌన్‌టైమ్ 0 min. షిఫ్ట్ హ్యాండోవర్‌లో నమోదైంది. ధన్యవాదాలు!

### M07-en. AC-12 compressor low air pressure, reserve (joseph, en)

- 🧑‍🔧 the compressor has low air pressure
- 🤖 AC-12 Screw Air Compressor 37 kW on Line 4: low pressure. I opened work order WO-1042. Shall I check the previous maintenance history?
- 🧑‍🔧 yes
- 🤖 Last time, on 15 Nov, the cause was Clogged air filter — Replaced air filter AF-12, part AF-12. Based on the history and the manual, the probable cause is Clogged air filter. Safety: - AF-12 (A, F, one, two): 3 available at Utility Store · Shelf 3, last counted 23 Nov. Is it in the bin? Shall I reserve it?
- 🧑‍🔧 yes
- 🤖 Please confirm: Reserve Compressor air filter element AF-12 (A, F, one, two), quantity 1, from Utility Store · Shelf 3. Is that correct — yes or no?
- 🧑‍🔧 yes
- 🤖 AF-12 is reserved — collect it from Utility Store · Shelf 3. Tell me when the machine is running again.
- 🧑‍🔧 the machine is running again
- 🤖 Please confirm: Machine restarted and running. Cause: Clogged air filter. Action: Replace air filter element. Parts: AF-12 (A, F, one, two) x1. Is that correct — yes or no?
- 🧑‍🔧 yes
- 🤖 WO-1042 is closed. Cause: Clogged air filter. Parts: AF-12 x1. Downtime 0 min. It is recorded for the shift handover. Thank you!

### M08-hi. WR-05 welding robot spatter, reserve contact tips (ravi, hi)

- 🧑‍🔧 welding robot mein bahut spatter aa raha hai, weld quality kharab
- 🤖 Line 4 ke WR-05 MIG Welding Robot mein weld spatter report hua. Work order WO-1042 khol diya. Kya main pichhli maintenance history check karun?
- 🧑‍🔧 haan
- 🤖 Pichhli baar 20 Nov ko Worn contact tip tha — Replaced contact tip, part WT-05. History aur manual ke hisaab se probable cause: Worn contact tip. Safety: Robot must be in T1 / teach mode with gate interlock active. WT-05 (W, T, zero, paanch) Welding crib mein 10 available hai, last count 27 Nov. Bin mein hai? Reserve karun?
- 🧑‍🔧 haan
- 🤖 Confirm kijiye: Reserve MIG contact tips (pack of 25) WT-05 (W, T, zero, paanch), quantity 1, from Welding crib. Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 WT-05 reserve ho gaya — Welding crib se le lijiye. Repair ke baad machine chalu ho to batayiye.
- 🧑‍🔧 machine chalu ho gayi
- 🤖 Confirm kijiye: Machine restarted and running. Cause: Worn contact tip. Action: Replace contact tip and clean nozzle. Parts: WT-05 (W, T, zero, paanch) x1. Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 WO-1042 close ho gaya. Cause: Worn contact tip. Parts: WT-05 x1. Downtime 0 min. Shift handover mein record ho gaya. Dhanyavaad!

### M08-kn. WR-05 welding robot spatter, reserve contact tips (manjunath, kn)

- 🧑‍🔧 welding robot alli tumba spatter barta ide, weld quality kettide
- 🤖 Line 4 WR-05 MIG Welding Robot — weld spatter. ವರ್ಕ್ ಆರ್ಡರ್ WO-1042 ತೆರೆದಿದ್ದೇನೆ. ಹಿಂದಿನ ನಿರ್ವಹಣಾ ಇತಿಹಾಸ ನೋಡಲೇ?
- 🧑‍🔧 haudu
- 🤖 ಹಿಂದಿನ ಬಾರಿ 20 Nov ರಂದು ಕಾರಣ Worn contact tip — Replaced contact tip, ಭಾಗ WT-05. ಇತಿಹಾಸ ಮತ್ತು ಕೈಪಿಡಿ ಪ್ರಕಾರ ಸಂಭವನೀಯ ಕಾರಣ: Worn contact tip. ಸುರಕ್ಷತೆ: Robot must be in T1 / teach mode with gate interlock active. WT-05 (W, T, ಸೊನ್ನೆ, ಐದು) Welding cribನಲ್ಲಿ 10 ಲಭ್ಯ, ಕೊನೆಯ ಎಣಿಕೆ 27 Nov. ಬಿನ್‌ನಲ್ಲಿ ಇದೆಯೇ? ಕಾಯ್ದಿರಿಸಲೇ?
- 🧑‍🔧 haudu
- 🤖 ದೃಢೀಕರಿಸಿ: Reserve MIG contact tips (pack of 25) WT-05 (W, T, ಸೊನ್ನೆ, ಐದು), quantity 1, from Welding crib. ಸರಿಯೇ — ಹೌದು ಅಥವಾ ಇಲ್ಲ?
- 🧑‍🔧 haudu
- 🤖 WT-05 ಕಾಯ್ದಿರಿಸಲಾಗಿದೆ — Welding cribನಿಂದ ತೆಗೆದುಕೊಳ್ಳಿ. ಮಷೀನ್ ಚಾಲೂ ಆದಾಗ ಹೇಳಿ.
- 🧑‍🔧 machine chalu aagide
- 🤖 Confirm kijiye: Machine restarted and running. Cause: Worn contact tip. Action: Replace contact tip and clean nozzle. Parts: WT-05 (W, T, zero, paanch) x1. Sahi hai — haan ya nahi?
- 🧑‍🔧 haudu
- 🤖 WO-1042 ಮುಚ್ಚಲಾಗಿದೆ. ಕಾರಣ: Worn contact tip. ಭಾಗಗಳು: WT-05 x1. ಡೌನ್‌ಟೈಮ್ 0 min. ಶಿಫ್ಟ್ ಹಸ್ತಾಂತರದಲ್ಲಿ ದಾಖಲಾಗಿದೆ. ಧನ್ಯವಾದ!

### M08-ta. WR-05 welding robot spatter, reserve contact tips (lakshmi, ta)

- 🧑‍🔧 welding robot la romba spatter varudhu, weld quality mosam
- 🤖 Line 4 WR-05 MIG Welding Robot — weld spatter. வேலை ஆணை WO-1042 திறந்தேன். முந்தைய பராமரிப்பு வரலாற்றைப் பார்க்கட்டுமா?
- 🧑‍🔧 aama
- 🤖 கடந்த முறை 20 Nov அன்று காரணம் Worn contact tip — Replaced contact tip, பாகம் WT-05. வரலாறு மற்றும் கையேட்டின்படி சாத்தியமான காரணம்: Worn contact tip. பாதுகாப்பு: Robot must be in T1 / teach mode with gate interlock active. WT-05 (W, T, பூஜ்யம், ஐந்து) Welding crib-இல் 10 உள்ளது, கடைசி எண்ணிக்கை 27 Nov. பின்னில் இருக்கிறதா? ஒதுக்கட்டுமா?
- 🧑‍🔧 aama
- 🤖 உறுதிப்படுத்துங்கள்: Reserve MIG contact tips (pack of 25) WT-05 (W, T, பூஜ்யம், ஐந்து), quantity 1, from Welding crib. சரியா — ஆமா இல்லையா?
- 🧑‍🔧 aama
- 🤖 WT-05 ஒதுக்கப்பட்டது — Welding crib-இல் எடுத்துக்கொள்ளுங்கள். மெஷின் ஓடியதும் சொல்லுங்கள்.
- 🧑‍🔧 machine odudhu
- 🤖 உறுதிப்படுத்துங்கள்: Machine restarted and running. Cause: Worn contact tip. Action: Replace contact tip and clean nozzle. Parts: WT-05 (W, T, பூஜ்யம், ஐந்து) x1. சரியா — ஆமா இல்லையா?
- 🧑‍🔧 aama
- 🤖 WO-1042 மூடப்பட்டது. காரணம்: Worn contact tip. பாகங்கள்: WT-05 x1. நிறுத்த நேரம் 0 min. ஷிஃப்ட் ஒப்படைப்பில் பதிவாகியது. நன்றி!

### M08-te. WR-05 welding robot spatter, reserve contact tips (venkatesh, te)

- 🧑‍🔧 welding robot lo chala spatter vastondi, weld quality baaledu
- 🤖 Line 4 WR-05 MIG Welding Robot — weld spatter. వర్క్ ఆర్డర్ WO-1042 తెరిచాను. గత నిర్వహణ చరిత్ర చూడమంటారా?
- 🧑‍🔧 avunu
- 🤖 గతసారి 20 Nov న కారణం Worn contact tip — Replaced contact tip, భాగం WT-05. చరిత్ర మరియు మాన్యువల్ ప్రకారం సంభావ్య కారణం: Worn contact tip. భద్రత: Robot must be in T1 / teach mode with gate interlock active. WT-05 (W, T, సున్నా, ఐదు) Welding cribలో 10 అందుబాటులో ఉంది, చివరి లెక్కింపు 27 Nov. బిన్‌లో ఉందా? రిజర్వ్ చేయమంటారా?
- 🧑‍🔧 avunu
- 🤖 నిర్ధారించండి: Reserve MIG contact tips (pack of 25) WT-05 (W, T, సున్నా, ఐదు), quantity 1, from Welding crib. సరైనదేనా — అవును లేదా కాదు?
- 🧑‍🔧 avunu
- 🤖 WT-05 రిజర్వ్ అయింది — Welding crib నుండి తీసుకోండి. మెషిన్ నడిచినప్పుడు చెప్పండి.
- 🧑‍🔧 machine nadustondi
- 🤖 నిర్ధారించండి: Machine restarted and running. Cause: Worn contact tip. Action: Replace contact tip and clean nozzle. Parts: WT-05 (W, T, సున్నా, ఐదు) x1. సరైనదేనా — అవును లేదా కాదు?
- 🧑‍🔧 avunu
- 🤖 WO-1042 మూసివేయబడింది. కారణం: Worn contact tip. భాగాలు: WT-05 x1. డౌన్‌టైమ్ 0 min. షిఫ్ట్ హ్యాండోవర్‌లో నమోదైంది. ధన్యవాదాలు!

### M08-en. WR-05 welding robot spatter, reserve contact tips (joseph, en)

- 🧑‍🔧 welding robot is throwing a lot of spatter, weld quality is bad
- 🤖 WR-05 MIG Welding Robot on Line 4: weld spatter. I opened work order WO-1042. Shall I check the previous maintenance history?
- 🧑‍🔧 yes
- 🤖 Last time, on 20 Nov, the cause was Worn contact tip — Replaced contact tip, part WT-05. Based on the history and the manual, the probable cause is Worn contact tip. Safety: Robot must be in T1 / teach mode with gate interlock active. WT-05 (W, T, zero, five): 10 available at Welding crib, last counted 27 Nov. Is it in the bin? Shall I reserve it?
- 🧑‍🔧 yes
- 🤖 Please confirm: Reserve MIG contact tips (pack of 25) WT-05 (W, T, zero, five), quantity 1, from Welding crib. Is that correct — yes or no?
- 🧑‍🔧 yes
- 🤖 WT-05 is reserved — collect it from Welding crib. Tell me when the machine is running again.
- 🧑‍🔧 the machine is running again
- 🤖 Please confirm: Machine restarted and running. Cause: Worn contact tip. Action: Replace contact tip and clean nozzle. Parts: WT-05 (W, T, zero, five) x1. Is that correct — yes or no?
- 🧑‍🔧 yes
- 🤖 WO-1042 is closed. Cause: Worn contact tip. Parts: WT-05 x1. Downtime 0 min. It is recorded for the shift handover. Thank you!

### M09-hi. Ambiguous 'press' -> clarify line -> rejected -> OEM alternative approved (ravi, hi)

- 🧑‍🔧 press band ho gaya, pressure drop
- 🤖 3 machines match ho rahi hain: PR-250 Hydraulic Press 250T (Line 3); PR-160 Hydraulic Press 160T (Line 1); PP-100 Mechanical Power Press 100T (Line 2). Kaunsi wali?
- 🧑‍🔧 line 3 wala
- 🤖 Line 3 ke PR-250 Hydraulic Press 250T mein pressure drop, machine stopped report hua. Work order WO-1042 khol diya. Kya main pichhli maintenance history check karun?
- 🧑‍🔧 haan
- 🤖 Pichhli baar 14 Oct ko Hydraulic seal leak tha — Replaced seal kit SK-250, topped up oil, bled air, part SK-250. History aur manual ke hisaab se probable cause: Hydraulic seal leak. Safety: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). Main stock check kar raha hoon... SK-250 (S, K, do, paanch, zero) stock mein 0 hai, last count 5 Nov. Hosur Hydraulics (local dealer) se ₹18,000 mein milega, 1 din mein. Purchase request propose karun?
- 🧑‍🔧 haan
- 🤖 Confirm kijiye: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, do, paanch, zero), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 ₹18,000 limit se zyada hai — ₹18,000 exceeds the supervisor limit of ₹10,000. Anand Kulkarni (Maintenance Head) ko approval bheja hai. Decision aate hi bataunga.
- ✅ Anand Kulkarni: reject
- 🤖 Anand Kulkarni ne request reject ki: Local dealer too costly, take OEM. Work order khula hai. Bharat Presses OEM se ₹14,500 mein 10 din mein mil sakta hai. Woh propose karun?
- 🧑‍🔧 haan
- 🤖 Confirm kijiye: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, do, paanch, zero), quantity 1, from Bharat Presses OEM, amount ₹14,500. Needs approval from Anand Kulkarni (Maintenance Head). Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 ₹14,500 limit se zyada hai — ₹14,500 exceeds the supervisor limit of ₹10,000. Anand Kulkarni (Maintenance Head) ko approval bheja hai. Decision aate hi bataunga.
- ✅ Anand Kulkarni: approve
- 🤖 Approval mil gaya — Anand Kulkarni ne approve kiya. Purchase request PR-311 raise ho gaya. Repair ke baad machine chalu ho to mujhe batayiye.
- 🧑‍🔧 machine chalu ho gayi
- 🤖 Confirm kijiye: Machine restarted and running. Cause: Hydraulic seal leak. Action: Replace hydraulic seal kit, inspect rod for scoring, top up oil and bleed air. Parts: SK-250 (S, K, do, paanch, zero) x1. Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 WO-1042 close ho gaya. Cause: Hydraulic seal leak. Parts: SK-250 x1 via PR-311. Downtime 0 min. Shift handover mein record ho gaya. Dhanyavaad!

### M09-kn. Ambiguous 'press' -> clarify line -> rejected -> OEM alternative approved (manjunath, kn)

- 🧑‍🔧 press nintide, pressure drop aagide
- 🤖 3 ಮಷೀನ್‌ಗಳು ಹೊಂದುತ್ತವೆ: PR-250 Hydraulic Press 250T (Line 3); PR-160 Hydraulic Press 160T (Line 1); PP-100 Mechanical Power Press 100T (Line 2). ಯಾವುದು?
- 🧑‍🔧 line 3 du
- 🤖 Line 3 PR-250 Hydraulic Press 250T — pressure drop, machine stopped. ವರ್ಕ್ ಆರ್ಡರ್ WO-1042 ತೆರೆದಿದ್ದೇನೆ. ಹಿಂದಿನ ನಿರ್ವಹಣಾ ಇತಿಹಾಸ ನೋಡಲೇ?
- 🧑‍🔧 haudu
- 🤖 ಹಿಂದಿನ ಬಾರಿ 14 Oct ರಂದು ಕಾರಣ Hydraulic seal leak — Replaced seal kit SK-250, topped up oil, bled air, ಭಾಗ SK-250. ಇತಿಹಾಸ ಮತ್ತು ಕೈಪಿಡಿ ಪ್ರಕಾರ ಸಂಭವನೀಯ ಕಾರಣ: Hydraulic seal leak. ಸುರಕ್ಷತೆ: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). ಸ್ಟಾಕ್ ಪರಿಶೀಲಿಸುತ್ತಿದ್ದೇನೆ... SK-250 (S, K, ಎರಡು, ಐದು, ಸೊನ್ನೆ) ಸ್ಟಾಕ್ 0, ಕೊನೆಯ ಎಣಿಕೆ 5 Nov. Hosur Hydraulics (local dealer) ₹18,000ಗೆ 1 ದಿನದಲ್ಲಿ ಕೊಡುತ್ತಾರೆ. ಖರೀದಿ ವಿನಂತಿ ಪ್ರಸ್ತಾಪಿಸಲೇ?
- 🧑‍🔧 haudu
- 🤖 ದೃಢೀಕರಿಸಿ: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, ಎರಡು, ಐದು, ಸೊನ್ನೆ), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). ಸರಿಯೇ — ಹೌದು ಅಥವಾ ಇಲ್ಲ?
- 🧑‍🔧 haudu
- 🤖 ₹18,000 ಮಿತಿಗಿಂತ ಹೆಚ್ಚು — ₹18,000 exceeds the supervisor limit of ₹10,000. Anand Kulkarni (Maintenance Head) ಅವರಿಗೆ ಅನುಮೋದನೆಗೆ ಕಳುಹಿಸಿದ್ದೇನೆ. ನಿರ್ಧಾರ ಬಂದ ತಕ್ಷಣ ಹೇಳುತ್ತೇನೆ.
- ✅ Anand Kulkarni: reject
- 🤖 Anand Kulkarni ವಿನಂತಿಯನ್ನು ತಿರಸ್ಕರಿಸಿದರು: Local dealer too costly, take OEM. ವರ್ಕ್ ಆರ್ಡರ್ ತೆರೆದಿದೆ. Bharat Presses OEM ₹14,500ಗೆ 10 ದಿನದಲ್ಲಿ ಕೊಡಬಹುದು. ಅದನ್ನು ಪ್ರಸ್ತಾಪಿಸಲೇ?
- 🧑‍🔧 haudu
- 🤖 ದೃಢೀಕರಿಸಿ: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, ಎರಡು, ಐದು, ಸೊನ್ನೆ), quantity 1, from Bharat Presses OEM, amount ₹14,500. Needs approval from Anand Kulkarni (Maintenance Head). ಸರಿಯೇ — ಹೌದು ಅಥವಾ ಇಲ್ಲ?
- 🧑‍🔧 haudu
- 🤖 ₹14,500 ಮಿತಿಗಿಂತ ಹೆಚ್ಚು — ₹14,500 exceeds the supervisor limit of ₹10,000. Anand Kulkarni (Maintenance Head) ಅವರಿಗೆ ಅನುಮೋದನೆಗೆ ಕಳುಹಿಸಿದ್ದೇನೆ. ನಿರ್ಧಾರ ಬಂದ ತಕ್ಷಣ ಹೇಳುತ್ತೇನೆ.
- ✅ Anand Kulkarni: approve
- 🤖 Anand Kulkarni ಅನುಮೋದಿಸಿದರು. ಖರೀದಿ ವಿನಂತಿ PR-311 ಸಲ್ಲಿಸಲಾಗಿದೆ. ದುರಸ್ತಿ ನಂತರ ಮಷೀನ್ ಚಾಲೂ ಆದಾಗ ಹೇಳಿ.
- 🧑‍🔧 machine chalu aagide
- 🤖 Confirm kijiye: Machine restarted and running. Cause: Hydraulic seal leak. Action: Replace hydraulic seal kit, inspect rod for scoring, top up oil and bleed air. Parts: SK-250 (S, K, do, paanch, zero) x1. Sahi hai — haan ya nahi?
- 🧑‍🔧 haudu
- 🤖 WO-1042 ಮುಚ್ಚಲಾಗಿದೆ. ಕಾರಣ: Hydraulic seal leak. ಭಾಗಗಳು: SK-250 x1 via PR-311. ಡೌನ್‌ಟೈಮ್ 0 min. ಶಿಫ್ಟ್ ಹಸ್ತಾಂತರದಲ್ಲಿ ದಾಖಲಾಗಿದೆ. ಧನ್ಯವಾದ!

### M09-ta. Ambiguous 'press' -> clarify line -> rejected -> OEM alternative approved (lakshmi, ta)

- 🧑‍🔧 press ninnuduchu, pressure drop
- 🤖 3 மெஷின்கள் பொருந்துகின்றன: PR-250 Hydraulic Press 250T (Line 3); PR-160 Hydraulic Press 160T (Line 1); PP-100 Mechanical Power Press 100T (Line 2). எது?
- 🧑‍🔧 line 3 la irukkuradhu
- 🤖 Line 3 PR-250 Hydraulic Press 250T — pressure drop, machine stopped. வேலை ஆணை WO-1042 திறந்தேன். முந்தைய பராமரிப்பு வரலாற்றைப் பார்க்கட்டுமா?
- 🧑‍🔧 aama
- 🤖 கடந்த முறை 14 Oct அன்று காரணம் Hydraulic seal leak — Replaced seal kit SK-250, topped up oil, bled air, பாகம் SK-250. வரலாறு மற்றும் கையேட்டின்படி சாத்தியமான காரணம்: Hydraulic seal leak. பாதுகாப்பு: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). ஸ்டாக் சரிபார்க்கிறேன்... SK-250 (S, K, இரண்டு, ஐந்து, பூஜ்யம்) இருப்பு 0, கடைசி எண்ணிக்கை 5 Nov. Hosur Hydraulics (local dealer) ₹18,000க்கு 1 நாளில் தருவார். கொள்முதல் கோரிக்கை முன்மொழியட்டுமா?
- 🧑‍🔧 aama
- 🤖 உறுதிப்படுத்துங்கள்: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, இரண்டு, ஐந்து, பூஜ்யம்), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). சரியா — ஆமா இல்லையா?
- 🧑‍🔧 aama
- 🤖 ₹18,000 வரம்பை மீறுகிறது — ₹18,000 exceeds the supervisor limit of ₹10,000. Anand Kulkarni (Maintenance Head) அவர்களுக்கு ஒப்புதலுக்கு அனுப்பினேன். முடிவு வந்ததும் சொல்கிறேன்.
- ✅ Anand Kulkarni: reject
- 🤖 Anand Kulkarni கோரிக்கையை நிராகரித்தார்: Local dealer too costly, take OEM. வேலை ஆணை திறந்தே உள்ளது. Bharat Presses OEM ₹14,500க்கு 10 நாளில் தர முடியும். அதை முன்மொழியட்டுமா?
- 🧑‍🔧 aama
- 🤖 உறுதிப்படுத்துங்கள்: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, இரண்டு, ஐந்து, பூஜ்யம்), quantity 1, from Bharat Presses OEM, amount ₹14,500. Needs approval from Anand Kulkarni (Maintenance Head). சரியா — ஆமா இல்லையா?
- 🧑‍🔧 aama
- 🤖 ₹14,500 வரம்பை மீறுகிறது — ₹14,500 exceeds the supervisor limit of ₹10,000. Anand Kulkarni (Maintenance Head) அவர்களுக்கு ஒப்புதலுக்கு அனுப்பினேன். முடிவு வந்ததும் சொல்கிறேன்.
- ✅ Anand Kulkarni: approve
- 🤖 Anand Kulkarni ஒப்புதல் அளித்தார். கொள்முதல் கோரிக்கை PR-311 எழுப்பப்பட்டது. பழுது முடிந்து மெஷின் ஓடியதும் சொல்லுங்கள்.
- 🧑‍🔧 machine odudhu
- 🤖 உறுதிப்படுத்துங்கள்: Machine restarted and running. Cause: Hydraulic seal leak. Action: Replace hydraulic seal kit, inspect rod for scoring, top up oil and bleed air. Parts: SK-250 (S, K, இரண்டு, ஐந்து, பூஜ்யம்) x1. சரியா — ஆமா இல்லையா?
- 🧑‍🔧 aama
- 🤖 WO-1042 மூடப்பட்டது. காரணம்: Hydraulic seal leak. பாகங்கள்: SK-250 x1 via PR-311. நிறுத்த நேரம் 0 min. ஷிஃப்ட் ஒப்படைப்பில் பதிவாகியது. நன்றி!

### M09-te. Ambiguous 'press' -> clarify line -> rejected -> OEM alternative approved (venkatesh, te)

- 🧑‍🔧 press aagipoyindi, pressure drop
- 🤖 3 మెషిన్లు సరిపోతున్నాయి: PR-250 Hydraulic Press 250T (Line 3); PR-160 Hydraulic Press 160T (Line 1); PP-100 Mechanical Power Press 100T (Line 2). ఏది?
- 🧑‍🔧 line 3 lo unnadi
- 🤖 Line 3 PR-250 Hydraulic Press 250T — pressure drop, machine stopped. వర్క్ ఆర్డర్ WO-1042 తెరిచాను. గత నిర్వహణ చరిత్ర చూడమంటారా?
- 🧑‍🔧 avunu
- 🤖 గతసారి 14 Oct న కారణం Hydraulic seal leak — Replaced seal kit SK-250, topped up oil, bled air, భాగం SK-250. చరిత్ర మరియు మాన్యువల్ ప్రకారం సంభావ్య కారణం: Hydraulic seal leak. భద్రత: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). స్టాక్ చూస్తున్నాను... SK-250 (S, K, రెండు, ఐదు, సున్నా) స్టాక్ 0, చివరి లెక్కింపు 5 Nov. Hosur Hydraulics (local dealer) ₹18,000కి 1 రోజుల్లో ఇస్తారు. కొనుగోలు అభ్యర్థన ప్రతిపాదించమంటారా?
- 🧑‍🔧 avunu
- 🤖 నిర్ధారించండి: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, రెండు, ఐదు, సున్నా), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). సరైనదేనా — అవును లేదా కాదు?
- 🧑‍🔧 avunu
- 🤖 ₹18,000 పరిమితి కంటే ఎక్కువ — ₹18,000 exceeds the supervisor limit of ₹10,000. Anand Kulkarni (Maintenance Head) గారికి ఆమోదం కోసం పంపాను. నిర్ణయం రాగానే చెబుతాను.
- ✅ Anand Kulkarni: reject
- 🤖 Anand Kulkarni అభ్యర్థనను తిరస్కరించారు: Local dealer too costly, take OEM. వర్క్ ఆర్డర్ తెరిచే ఉంది. Bharat Presses OEM ₹14,500కి 10 రోజుల్లో ఇవ్వగలరు. దాన్ని ప్రతిపాదించమంటారా?
- 🧑‍🔧 avunu
- 🤖 నిర్ధారించండి: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, రెండు, ఐదు, సున్నా), quantity 1, from Bharat Presses OEM, amount ₹14,500. Needs approval from Anand Kulkarni (Maintenance Head). సరైనదేనా — అవును లేదా కాదు?
- 🧑‍🔧 avunu
- 🤖 ₹14,500 పరిమితి కంటే ఎక్కువ — ₹14,500 exceeds the supervisor limit of ₹10,000. Anand Kulkarni (Maintenance Head) గారికి ఆమోదం కోసం పంపాను. నిర్ణయం రాగానే చెబుతాను.
- ✅ Anand Kulkarni: approve
- 🤖 Anand Kulkarni ఆమోదించారు. కొనుగోలు అభ్యర్థన PR-311 పంపబడింది. రిపేర్ తర్వాత మెషిన్ నడిచినప్పుడు చెప్పండి.
- 🧑‍🔧 machine nadustondi
- 🤖 నిర్ధారించండి: Machine restarted and running. Cause: Hydraulic seal leak. Action: Replace hydraulic seal kit, inspect rod for scoring, top up oil and bleed air. Parts: SK-250 (S, K, రెండు, ఐదు, సున్నా) x1. సరైనదేనా — అవును లేదా కాదు?
- 🧑‍🔧 avunu
- 🤖 WO-1042 మూసివేయబడింది. కారణం: Hydraulic seal leak. భాగాలు: SK-250 x1 via PR-311. డౌన్‌టైమ్ 0 min. షిఫ్ట్ హ్యాండోవర్‌లో నమోదైంది. ధన్యవాదాలు!

### M09-en. Ambiguous 'press' -> clarify line -> rejected -> OEM alternative approved (joseph, en)

- 🧑‍🔧 the press stopped, pressure drop
- 🤖 3 machines match: PR-250 Hydraulic Press 250T (Line 3); PR-160 Hydraulic Press 160T (Line 1); PP-100 Mechanical Power Press 100T (Line 2). Which one is it?
- 🧑‍🔧 the one on line 3
- 🤖 PR-250 Hydraulic Press 250T on Line 3: pressure drop, machine stopped. I opened work order WO-1042. Shall I check the previous maintenance history?
- 🧑‍🔧 yes
- 🤖 Last time, on 14 Oct, the cause was Hydraulic seal leak — Replaced seal kit SK-250, topped up oil, bled air, part SK-250. Based on the history and the manual, the probable cause is Hydraulic seal leak. Safety: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). Checking stock... SK-250 (S, K, two, five, zero) has 0 in stock, last counted 5 Nov. Hosur Hydraulics (local dealer) can supply it for ₹18,000 in 1 days. Shall I propose a purchase request?
- 🧑‍🔧 yes
- 🤖 Please confirm: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, two, five, zero), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). Is that correct — yes or no?
- 🧑‍🔧 yes
- 🤖 ₹18,000 is over the limit — ₹18,000 exceeds the supervisor limit of ₹10,000. I have sent it to Anand Kulkarni (Maintenance Head) for approval and will tell you as soon as they decide.
- ✅ Anand Kulkarni: reject
- 🤖 Anand Kulkarni rejected the request: Local dealer too costly, take OEM. The work order stays open. Bharat Presses OEM can supply it for ₹14,500 in 10 days. Shall I propose that instead?
- 🧑‍🔧 yes
- 🤖 Please confirm: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, two, five, zero), quantity 1, from Bharat Presses OEM, amount ₹14,500. Needs approval from Anand Kulkarni (Maintenance Head). Is that correct — yes or no?
- 🧑‍🔧 yes
- 🤖 ₹14,500 is over the limit — ₹14,500 exceeds the supervisor limit of ₹10,000. I have sent it to Anand Kulkarni (Maintenance Head) for approval and will tell you as soon as they decide.
- ✅ Anand Kulkarni: approve
- 🤖 Approved by Anand Kulkarni. Purchase request PR-311 has been raised. Tell me when the machine is running again after the repair.
- 🧑‍🔧 the machine is running again
- 🤖 Please confirm: Machine restarted and running. Cause: Hydraulic seal leak. Action: Replace hydraulic seal kit, inspect rod for scoring, top up oil and bleed air. Parts: SK-250 (S, K, two, five, zero) x1. Is that correct — yes or no?
- 🧑‍🔧 yes
- 🤖 WO-1042 is closed. Cause: Hydraulic seal leak. Parts: SK-250 x1 via PR-311. Downtime 0 min. It is recorded for the shift handover. Thank you!

### M10-hi. Stock mismatch: system shows HF-10, bin empty -> purchase within supervisor limit (ravi, hi)

- 🧑‍🔧 bada press ka oil garam ho raha hai, slow chal raha
- 🤖 Line 3 ke PR-250 Hydraulic Press 250T mein overheating report hua. Work order WO-1042 khol diya. Kya main pichhli maintenance history check karun?
- 🧑‍🔧 haan
- 🤖 Pichhli baar 14 Oct ko Hydraulic seal leak tha — Replaced seal kit SK-250, topped up oil, bled air, part SK-250. History aur manual ke hisaab se probable cause: Clogged hydraulic filter. Safety: Stop the pump and depressurise before changing the filter. HF-10 (H, F, ek, zero) Main Stores · Bin B-02 mein 4 available hai, last count 5 Nov. Bin mein hai? Reserve karun?
- 🧑‍🔧 Nahi, khaali hai
- 🤖 Theek hai, HF-10 ka stock mismatch stores aur supervisor ko flag kar diya. Main stock check kar raha hoon... HF-10 (H, F, ek, zero) stock mein 0 hai, last count 5 Nov. Hosur Hydraulics (local dealer) se ₹2,400 mein milega, 1 din mein. Purchase request propose karun?
- 🧑‍🔧 haan
- 🤖 Confirm kijiye: Purchase request: Hydraulic return-line filter 10 µm HF-10 (H, F, ek, zero), quantity 1, from Hosur Hydraulics (local dealer), amount ₹2,400. Needs approval from Suresh Patil (Supervisor). Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 ₹2,400 limit se zyada hai — ₹2,400 exceeds Ravi Kumar's limit of ₹0. Suresh Patil (Supervisor) ko approval bheja hai. Decision aate hi bataunga.
- ✅ Suresh Patil: approve
- 🤖 Approval mil gaya — Suresh Patil ne approve kiya. Purchase request PR-311 raise ho gaya. Repair ke baad machine chalu ho to mujhe batayiye.
- 🧑‍🔧 machine chalu ho gayi
- 🤖 Confirm kijiye: Machine restarted and running. Cause: Clogged hydraulic filter. Action: Replace return-line filter and check oil cleanliness. Parts: HF-10 (H, F, ek, zero) x1. Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 WO-1042 close ho gaya. Cause: Clogged hydraulic filter. Parts: HF-10 x1 via PR-311. Downtime 0 min. Shift handover mein record ho gaya. Dhanyavaad!

### M10-kn. Stock mismatch: system shows HF-10, bin empty -> purchase within supervisor limit (manjunath, kn)

- 🧑‍🔧 dodda press oil garam aagtide, slow aagide
- 🤖 Line 3 PR-250 Hydraulic Press 250T — overheating. ವರ್ಕ್ ಆರ್ಡರ್ WO-1042 ತೆರೆದಿದ್ದೇನೆ. ಹಿಂದಿನ ನಿರ್ವಹಣಾ ಇತಿಹಾಸ ನೋಡಲೇ?
- 🧑‍🔧 haudu
- 🤖 ಹಿಂದಿನ ಬಾರಿ 14 Oct ರಂದು ಕಾರಣ Hydraulic seal leak — Replaced seal kit SK-250, topped up oil, bled air, ಭಾಗ SK-250. ಇತಿಹಾಸ ಮತ್ತು ಕೈಪಿಡಿ ಪ್ರಕಾರ ಸಂಭವನೀಯ ಕಾರಣ: Clogged hydraulic filter. ಸುರಕ್ಷತೆ: Stop the pump and depressurise before changing the filter. HF-10 (H, F, ಒಂದು, ಸೊನ್ನೆ) Main Stores · Bin B-02ನಲ್ಲಿ 4 ಲಭ್ಯ, ಕೊನೆಯ ಎಣಿಕೆ 5 Nov. ಬಿನ್‌ನಲ್ಲಿ ಇದೆಯೇ? ಕಾಯ್ದಿರಿಸಲೇ?
- 🧑‍🔧 Illa, bin khaali ide
- 🤖 ಸರಿ, HF-10 ಸ್ಟಾಕ್ ವ್ಯತ್ಯಾಸವನ್ನು ಸ್ಟೋರ್ಸ್ ಮತ್ತು ಮೇಲ್ವಿಚಾರಕರಿಗೆ ತಿಳಿಸಿದ್ದೇನೆ. ಸ್ಟಾಕ್ ಪರಿಶೀಲಿಸುತ್ತಿದ್ದೇನೆ... HF-10 (H, F, ಒಂದು, ಸೊನ್ನೆ) ಸ್ಟಾಕ್ 0, ಕೊನೆಯ ಎಣಿಕೆ 5 Nov. Hosur Hydraulics (local dealer) ₹2,400ಗೆ 1 ದಿನದಲ್ಲಿ ಕೊಡುತ್ತಾರೆ. ಖರೀದಿ ವಿನಂತಿ ಪ್ರಸ್ತಾಪಿಸಲೇ?
- 🧑‍🔧 haudu
- 🤖 ದೃಢೀಕರಿಸಿ: Purchase request: Hydraulic return-line filter 10 µm HF-10 (H, F, ಒಂದು, ಸೊನ್ನೆ), quantity 1, from Hosur Hydraulics (local dealer), amount ₹2,400. Needs approval from Suresh Patil (Supervisor). ಸರಿಯೇ — ಹೌದು ಅಥವಾ ಇಲ್ಲ?
- 🧑‍🔧 haudu
- 🤖 ₹2,400 ಮಿತಿಗಿಂತ ಹೆಚ್ಚು — ₹2,400 exceeds Manjunath Gowda's limit of ₹0. Suresh Patil (Supervisor) ಅವರಿಗೆ ಅನುಮೋದನೆಗೆ ಕಳುಹಿಸಿದ್ದೇನೆ. ನಿರ್ಧಾರ ಬಂದ ತಕ್ಷಣ ಹೇಳುತ್ತೇನೆ.
- ✅ Suresh Patil: approve
- 🤖 Suresh Patil ಅನುಮೋದಿಸಿದರು. ಖರೀದಿ ವಿನಂತಿ PR-311 ಸಲ್ಲಿಸಲಾಗಿದೆ. ದುರಸ್ತಿ ನಂತರ ಮಷೀನ್ ಚಾಲೂ ಆದಾಗ ಹೇಳಿ.
- 🧑‍🔧 machine chalu aagide
- 🤖 Confirm kijiye: Machine restarted and running. Cause: Clogged hydraulic filter. Action: Replace return-line filter and check oil cleanliness. Parts: HF-10 (H, F, ek, zero) x1. Sahi hai — haan ya nahi?
- 🧑‍🔧 haudu
- 🤖 WO-1042 ಮುಚ್ಚಲಾಗಿದೆ. ಕಾರಣ: Clogged hydraulic filter. ಭಾಗಗಳು: HF-10 x1 via PR-311. ಡೌನ್‌ಟೈಮ್ 0 min. ಶಿಫ್ಟ್ ಹಸ್ತಾಂತರದಲ್ಲಿ ದಾಖಲಾಗಿದೆ. ಧನ್ಯವಾದ!

### M10-ta. Stock mismatch: system shows HF-10, bin empty -> purchase within supervisor limit (lakshmi, ta)

- 🧑‍🔧 periya press oil romba garam, slow ah irukku
- 🤖 Line 3 PR-250 Hydraulic Press 250T — overheating. வேலை ஆணை WO-1042 திறந்தேன். முந்தைய பராமரிப்பு வரலாற்றைப் பார்க்கட்டுமா?
- 🧑‍🔧 aama
- 🤖 கடந்த முறை 14 Oct அன்று காரணம் Hydraulic seal leak — Replaced seal kit SK-250, topped up oil, bled air, பாகம் SK-250. வரலாறு மற்றும் கையேட்டின்படி சாத்தியமான காரணம்: Clogged hydraulic filter. பாதுகாப்பு: Stop the pump and depressurise before changing the filter. HF-10 (H, F, ஒன்று, பூஜ்யம்) Main Stores · Bin B-02-இல் 4 உள்ளது, கடைசி எண்ணிக்கை 5 Nov. பின்னில் இருக்கிறதா? ஒதுக்கட்டுமா?
- 🧑‍🔧 Illai, bin khaali
- 🤖 Theek hai, HF-10 ka stock mismatch stores aur supervisor ko flag kar diya. Main stock check kar raha hoon... HF-10 (H, F, ek, zero) stock mein 0 hai, last count 5 Nov. Hosur Hydraulics (local dealer) se ₹2,400 mein milega, 1 din mein. Purchase request propose karun?
- 🧑‍🔧 aama
- 🤖 உறுதிப்படுத்துங்கள்: Purchase request: Hydraulic return-line filter 10 µm HF-10 (H, F, ஒன்று, பூஜ்யம்), quantity 1, from Hosur Hydraulics (local dealer), amount ₹2,400. Needs approval from Suresh Patil (Supervisor). சரியா — ஆமா இல்லையா?
- 🧑‍🔧 aama
- 🤖 ₹2,400 வரம்பை மீறுகிறது — ₹2,400 exceeds Lakshmi Narayanan's limit of ₹0. Suresh Patil (Supervisor) அவர்களுக்கு ஒப்புதலுக்கு அனுப்பினேன். முடிவு வந்ததும் சொல்கிறேன்.
- ✅ Suresh Patil: approve
- 🤖 Suresh Patil ஒப்புதல் அளித்தார். கொள்முதல் கோரிக்கை PR-311 எழுப்பப்பட்டது. பழுது முடிந்து மெஷின் ஓடியதும் சொல்லுங்கள்.
- 🧑‍🔧 machine odudhu
- 🤖 உறுதிப்படுத்துங்கள்: Machine restarted and running. Cause: Clogged hydraulic filter. Action: Replace return-line filter and check oil cleanliness. Parts: HF-10 (H, F, ஒன்று, பூஜ்யம்) x1. சரியா — ஆமா இல்லையா?
- 🧑‍🔧 aama
- 🤖 WO-1042 மூடப்பட்டது. காரணம்: Clogged hydraulic filter. பாகங்கள்: HF-10 x1 via PR-311. நிறுத்த நேரம் 0 min. ஷிஃப்ட் ஒப்படைப்பில் பதிவாகியது. நன்றி!

### M10-te. Stock mismatch: system shows HF-10, bin empty -> purchase within supervisor limit (venkatesh, te)

- 🧑‍🔧 pedda press oil chala vedi ga undi, slow ga undi
- 🤖 Line 3 PR-250 Hydraulic Press 250T — overheating. వర్క్ ఆర్డర్ WO-1042 తెరిచాను. గత నిర్వహణ చరిత్ర చూడమంటారా?
- 🧑‍🔧 avunu
- 🤖 గతసారి 14 Oct న కారణం Hydraulic seal leak — Replaced seal kit SK-250, topped up oil, bled air, భాగం SK-250. చరిత్ర మరియు మాన్యువల్ ప్రకారం సంభావ్య కారణం: Clogged hydraulic filter. భద్రత: Stop the pump and depressurise before changing the filter. HF-10 (H, F, ఒకటి, సున్నా) Main Stores · Bin B-02లో 4 అందుబాటులో ఉంది, చివరి లెక్కింపు 5 Nov. బిన్‌లో ఉందా? రిజర్వ్ చేయమంటారా?
- 🧑‍🔧 Ledu, bin khaali ga undi
- 🤖 సరే, HF-10 స్టాక్ తేడాను స్టోర్స్ మరియు సూపర్‌వైజర్‌కు తెలియజేశాను. స్టాక్ చూస్తున్నాను... HF-10 (H, F, ఒకటి, సున్నా) స్టాక్ 0, చివరి లెక్కింపు 5 Nov. Hosur Hydraulics (local dealer) ₹2,400కి 1 రోజుల్లో ఇస్తారు. కొనుగోలు అభ్యర్థన ప్రతిపాదించమంటారా?
- 🧑‍🔧 avunu
- 🤖 నిర్ధారించండి: Purchase request: Hydraulic return-line filter 10 µm HF-10 (H, F, ఒకటి, సున్నా), quantity 1, from Hosur Hydraulics (local dealer), amount ₹2,400. Needs approval from Suresh Patil (Supervisor). సరైనదేనా — అవును లేదా కాదు?
- 🧑‍🔧 avunu
- 🤖 ₹2,400 పరిమితి కంటే ఎక్కువ — ₹2,400 exceeds Venkatesh Naidu's limit of ₹0. Suresh Patil (Supervisor) గారికి ఆమోదం కోసం పంపాను. నిర్ణయం రాగానే చెబుతాను.
- ✅ Suresh Patil: approve
- 🤖 Suresh Patil ఆమోదించారు. కొనుగోలు అభ్యర్థన PR-311 పంపబడింది. రిపేర్ తర్వాత మెషిన్ నడిచినప్పుడు చెప్పండి.
- 🧑‍🔧 machine nadustondi
- 🤖 నిర్ధారించండి: Machine restarted and running. Cause: Clogged hydraulic filter. Action: Replace return-line filter and check oil cleanliness. Parts: HF-10 (H, F, ఒకటి, సున్నా) x1. సరైనదేనా — అవును లేదా కాదు?
- 🧑‍🔧 avunu
- 🤖 WO-1042 మూసివేయబడింది. కారణం: Clogged hydraulic filter. భాగాలు: HF-10 x1 via PR-311. డౌన్‌టైమ్ 0 min. షిఫ్ట్ హ్యాండోవర్‌లో నమోదైంది. ధన్యవాదాలు!

### M10-en. Stock mismatch: system shows HF-10, bin empty -> purchase within supervisor limit (joseph, en)

- 🧑‍🔧 the big press oil is overheating, running slow
- 🤖 PR-250 Hydraulic Press 250T on Line 3: the big press oil is overheating, running slow. I opened work order WO-1042. Shall I check the previous maintenance history?
- 🧑‍🔧 yes
- 🤖 Last time, on 14 Oct, the cause was Hydraulic seal leak — Replaced seal kit SK-250, topped up oil, bled air, part SK-250. Based on the history and the manual, the probable cause is Clogged hydraulic filter. Safety: Stop the pump and depressurise before changing the filter. HF-10 (H, F, one, zero): 4 available at Main Stores · Bin B-02, last counted 5 Nov. Is it in the bin? Shall I reserve it?
- 🧑‍🔧 No, the bin is empty
- 🤖 Understood, I have flagged the HF-10 stock mismatch to stores and the supervisor. Checking stock... HF-10 (H, F, one, zero) has 0 in stock, last counted 5 Nov. Hosur Hydraulics (local dealer) can supply it for ₹2,400 in 1 days. Shall I propose a purchase request?
- 🧑‍🔧 yes
- 🤖 Please confirm: Purchase request: Hydraulic return-line filter 10 µm HF-10 (H, F, one, zero), quantity 1, from Hosur Hydraulics (local dealer), amount ₹2,400. Needs approval from Suresh Patil (Supervisor). Is that correct — yes or no?
- 🧑‍🔧 yes
- 🤖 ₹2,400 is over the limit — ₹2,400 exceeds Joseph D'Souza's limit of ₹0. I have sent it to Suresh Patil (Supervisor) for approval and will tell you as soon as they decide.
- ✅ Suresh Patil: approve
- 🤖 Approved by Suresh Patil. Purchase request PR-311 has been raised. Tell me when the machine is running again after the repair.
- 🧑‍🔧 the machine is running again
- 🤖 Please confirm: Machine restarted and running. Cause: Clogged hydraulic filter. Action: Replace return-line filter and check oil cleanliness. Parts: HF-10 (H, F, one, zero) x1. Is that correct — yes or no?
- 🧑‍🔧 yes
- 🤖 WO-1042 is closed. Cause: Clogged hydraulic filter. Parts: HF-10 x1 via PR-311. Downtime 0 min. It is recorded for the shift handover. Thank you!

### M11-hi. Technician declines the history, workflow still grounded (ravi, hi)

- 🧑‍🔧 line 3 conveyor belt slip ho raha
- 🤖 Line 3 ke CV-03 Press Shop Transfer Conveyor mein belt slipping report hua. Work order WO-1042 khol diya. Kya main pichhli maintenance history check karun?
- 🧑‍🔧 nahi
- 🤖 History aur manual ke hisaab se probable cause: Belt worn or slipping. Safety: Isolate the drive before touching the belt. BLT-C30 (B, L, T, C, teen, zero) Main Stores · Rack R-2 mein 1 available hai, last count 23 Oct. Bin mein hai? Reserve karun?
- 🧑‍🔧 haan
- 🤖 Confirm kijiye: Reserve Conveyor belt 300 mm (BC-30) BLT-C30 (B, L, T, C, teen, zero), quantity 1, from Main Stores · Rack R-2. Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 BLT-C30 reserve ho gaya — Main Stores · Rack R-2 se le lijiye. Repair ke baad machine chalu ho to batayiye.
- 🧑‍🔧 machine chalu ho gayi
- 🤖 Confirm kijiye: Machine restarted and running. Cause: Belt worn or slipping. Action: Replace belt and re-tension. Parts: BLT-C30 (B, L, T, C, teen, zero) x1. Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 WO-1042 close ho gaya. Cause: Belt worn or slipping. Parts: BLT-C30 x1. Downtime 0 min. Shift handover mein record ho gaya. Dhanyavaad!

### M11-kn. Technician declines the history, workflow still grounded (manjunath, kn)

- 🧑‍🔧 line 3 conveyor belt slip aagtide
- 🤖 Line 3 CV-03 Press Shop Transfer Conveyor — belt slipping. ವರ್ಕ್ ಆರ್ಡರ್ WO-1042 ತೆರೆದಿದ್ದೇನೆ. ಹಿಂದಿನ ನಿರ್ವಹಣಾ ಇತಿಹಾಸ ನೋಡಲೇ?
- 🧑‍🔧 illa
- 🤖 ಇತಿಹಾಸ ಮತ್ತು ಕೈಪಿಡಿ ಪ್ರಕಾರ ಸಂಭವನೀಯ ಕಾರಣ: Belt worn or slipping. ಸುರಕ್ಷತೆ: Isolate the drive before touching the belt. BLT-C30 (B, L, T, C, ಮೂರು, ಸೊನ್ನೆ) Main Stores · Rack R-2ನಲ್ಲಿ 1 ಲಭ್ಯ, ಕೊನೆಯ ಎಣಿಕೆ 23 Oct. ಬಿನ್‌ನಲ್ಲಿ ಇದೆಯೇ? ಕಾಯ್ದಿರಿಸಲೇ?
- 🧑‍🔧 haudu
- 🤖 ದೃಢೀಕರಿಸಿ: Reserve Conveyor belt 300 mm (BC-30) BLT-C30 (B, L, T, C, ಮೂರು, ಸೊನ್ನೆ), quantity 1, from Main Stores · Rack R-2. ಸರಿಯೇ — ಹೌದು ಅಥವಾ ಇಲ್ಲ?
- 🧑‍🔧 haudu
- 🤖 BLT-C30 ಕಾಯ್ದಿರಿಸಲಾಗಿದೆ — Main Stores · Rack R-2ನಿಂದ ತೆಗೆದುಕೊಳ್ಳಿ. ಮಷೀನ್ ಚಾಲೂ ಆದಾಗ ಹೇಳಿ.
- 🧑‍🔧 machine chalu aagide
- 🤖 Confirm kijiye: Machine restarted and running. Cause: Belt worn or slipping. Action: Replace belt and re-tension. Parts: BLT-C30 (B, L, T, C, teen, zero) x1. Sahi hai — haan ya nahi?
- 🧑‍🔧 haudu
- 🤖 WO-1042 ಮುಚ್ಚಲಾಗಿದೆ. ಕಾರಣ: Belt worn or slipping. ಭಾಗಗಳು: BLT-C30 x1. ಡೌನ್‌ಟೈಮ್ 0 min. ಶಿಫ್ಟ್ ಹಸ್ತಾಂತರದಲ್ಲಿ ದಾಖಲಾಗಿದೆ. ಧನ್ಯವಾದ!

### M11-ta. Technician declines the history, workflow still grounded (lakshmi, ta)

- 🧑‍🔧 line 3 conveyor belt slip aagudhu
- 🤖 Line 3 CV-03 Press Shop Transfer Conveyor — belt slipping. வேலை ஆணை WO-1042 திறந்தேன். முந்தைய பராமரிப்பு வரலாற்றைப் பார்க்கட்டுமா?
- 🧑‍🔧 illai
- 🤖 வரலாறு மற்றும் கையேட்டின்படி சாத்தியமான காரணம்: Belt worn or slipping. பாதுகாப்பு: Isolate the drive before touching the belt. BLT-C30 (B, L, T, C, மூன்று, பூஜ்யம்) Main Stores · Rack R-2-இல் 1 உள்ளது, கடைசி எண்ணிக்கை 23 Oct. பின்னில் இருக்கிறதா? ஒதுக்கட்டுமா?
- 🧑‍🔧 aama
- 🤖 உறுதிப்படுத்துங்கள்: Reserve Conveyor belt 300 mm (BC-30) BLT-C30 (B, L, T, C, மூன்று, பூஜ்யம்), quantity 1, from Main Stores · Rack R-2. சரியா — ஆமா இல்லையா?
- 🧑‍🔧 aama
- 🤖 BLT-C30 ஒதுக்கப்பட்டது — Main Stores · Rack R-2-இல் எடுத்துக்கொள்ளுங்கள். மெஷின் ஓடியதும் சொல்லுங்கள்.
- 🧑‍🔧 machine odudhu
- 🤖 உறுதிப்படுத்துங்கள்: Machine restarted and running. Cause: Belt worn or slipping. Action: Replace belt and re-tension. Parts: BLT-C30 (B, L, T, C, மூன்று, பூஜ்யம்) x1. சரியா — ஆமா இல்லையா?
- 🧑‍🔧 aama
- 🤖 WO-1042 மூடப்பட்டது. காரணம்: Belt worn or slipping. பாகங்கள்: BLT-C30 x1. நிறுத்த நேரம் 0 min. ஷிஃப்ட் ஒப்படைப்பில் பதிவாகியது. நன்றி!

### M11-te. Technician declines the history, workflow still grounded (venkatesh, te)

- 🧑‍🔧 line 3 conveyor belt slip avutondi
- 🤖 Line 3 CV-03 Press Shop Transfer Conveyor — belt slipping. వర్క్ ఆర్డర్ WO-1042 తెరిచాను. గత నిర్వహణ చరిత్ర చూడమంటారా?
- 🧑‍🔧 ledu
- 🤖 చరిత్ర మరియు మాన్యువల్ ప్రకారం సంభావ్య కారణం: Belt worn or slipping. భద్రత: Isolate the drive before touching the belt. BLT-C30 (B, L, T, C, మూడు, సున్నా) Main Stores · Rack R-2లో 1 అందుబాటులో ఉంది, చివరి లెక్కింపు 23 Oct. బిన్‌లో ఉందా? రిజర్వ్ చేయమంటారా?
- 🧑‍🔧 avunu
- 🤖 నిర్ధారించండి: Reserve Conveyor belt 300 mm (BC-30) BLT-C30 (B, L, T, C, మూడు, సున్నా), quantity 1, from Main Stores · Rack R-2. సరైనదేనా — అవును లేదా కాదు?
- 🧑‍🔧 avunu
- 🤖 BLT-C30 రిజర్వ్ అయింది — Main Stores · Rack R-2 నుండి తీసుకోండి. మెషిన్ నడిచినప్పుడు చెప్పండి.
- 🧑‍🔧 machine nadustondi
- 🤖 నిర్ధారించండి: Machine restarted and running. Cause: Belt worn or slipping. Action: Replace belt and re-tension. Parts: BLT-C30 (B, L, T, C, మూడు, సున్నా) x1. సరైనదేనా — అవును లేదా కాదు?
- 🧑‍🔧 avunu
- 🤖 WO-1042 మూసివేయబడింది. కారణం: Belt worn or slipping. భాగాలు: BLT-C30 x1. డౌన్‌టైమ్ 0 min. షిఫ్ట్ హ్యాండోవర్‌లో నమోదైంది. ధన్యవాదాలు!

### M11-en. Technician declines the history, workflow still grounded (joseph, en)

- 🧑‍🔧 line 3 conveyor belt is slipping
- 🤖 CV-03 Press Shop Transfer Conveyor on Line 3: slipping. I opened work order WO-1042. Shall I check the previous maintenance history?
- 🧑‍🔧 no
- 🤖 Based on the history and the manual, the probable cause is Belt worn or slipping. Safety: Isolate the drive before touching the belt. BLT-C30 (B, L, T, C, three, zero): 1 available at Main Stores · Rack R-2, last counted 23 Oct. Is it in the bin? Shall I reserve it?
- 🧑‍🔧 yes
- 🤖 Please confirm: Reserve Conveyor belt 300 mm (BC-30) BLT-C30 (B, L, T, C, three, zero), quantity 1, from Main Stores · Rack R-2. Is that correct — yes or no?
- 🧑‍🔧 yes
- 🤖 BLT-C30 is reserved — collect it from Main Stores · Rack R-2. Tell me when the machine is running again.
- 🧑‍🔧 the machine is running again
- 🤖 Please confirm: Machine restarted and running. Cause: Belt worn or slipping. Action: Replace belt and re-tension. Parts: BLT-C30 (B, L, T, C, three, zero) x1. Is that correct — yes or no?
- 🧑‍🔧 yes
- 🤖 WO-1042 is closed. Cause: Belt worn or slipping. Parts: BLT-C30 x1. Downtime 0 min. It is recorded for the shift handover. Thank you!

### M12-hi. Restart fails -> work order stays open (ravi, hi)

- 🧑‍🔧 line 3 conveyor belt slip ho raha
- 🤖 Line 3 ke CV-03 Press Shop Transfer Conveyor mein belt slipping report hua. Work order WO-1042 khol diya. Kya main pichhli maintenance history check karun?
- 🧑‍🔧 haan
- 🤖 Pichhli baar 5 Nov ko Belt worn or slipping tha — Replaced conveyor belt BLT-C30, part BLT-C30. History aur manual ke hisaab se probable cause: Belt worn or slipping. Safety: Isolate the drive before touching the belt. BLT-C30 (B, L, T, C, teen, zero) Main Stores · Rack R-2 mein 1 available hai, last count 23 Oct. Bin mein hai? Reserve karun?
- 🧑‍🔧 haan
- 🤖 Confirm kijiye: Reserve Conveyor belt 300 mm (BC-30) BLT-C30 (B, L, T, C, teen, zero), quantity 1, from Main Stores · Rack R-2. Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 BLT-C30 reserve ho gaya — Main Stores · Rack R-2 se le lijiye. Repair ke baad machine chalu ho to batayiye.
- 🧑‍🔧 nahi, machine start nahi hui, fail
- 🤖 Confirm kijiye: Machine did NOT restart. Notes: nahi, machine start nahi hui, fail. Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 Restart fail record kar liya. Work order khula hai. Ab kya symptom dikh raha hai?

### M12-kn. Restart fails -> work order stays open (manjunath, kn)

- 🧑‍🔧 line 3 conveyor belt slip aagtide
- 🤖 Line 3 CV-03 Press Shop Transfer Conveyor — belt slipping. ವರ್ಕ್ ಆರ್ಡರ್ WO-1042 ತೆರೆದಿದ್ದೇನೆ. ಹಿಂದಿನ ನಿರ್ವಹಣಾ ಇತಿಹಾಸ ನೋಡಲೇ?
- 🧑‍🔧 haudu
- 🤖 ಹಿಂದಿನ ಬಾರಿ 5 Nov ರಂದು ಕಾರಣ Belt worn or slipping — Replaced conveyor belt BLT-C30, ಭಾಗ BLT-C30. ಇತಿಹಾಸ ಮತ್ತು ಕೈಪಿಡಿ ಪ್ರಕಾರ ಸಂಭವನೀಯ ಕಾರಣ: Belt worn or slipping. ಸುರಕ್ಷತೆ: Isolate the drive before touching the belt. BLT-C30 (B, L, T, C, ಮೂರು, ಸೊನ್ನೆ) Main Stores · Rack R-2ನಲ್ಲಿ 1 ಲಭ್ಯ, ಕೊನೆಯ ಎಣಿಕೆ 23 Oct. ಬಿನ್‌ನಲ್ಲಿ ಇದೆಯೇ? ಕಾಯ್ದಿರಿಸಲೇ?
- 🧑‍🔧 haudu
- 🤖 ದೃಢೀಕರಿಸಿ: Reserve Conveyor belt 300 mm (BC-30) BLT-C30 (B, L, T, C, ಮೂರು, ಸೊನ್ನೆ), quantity 1, from Main Stores · Rack R-2. ಸರಿಯೇ — ಹೌದು ಅಥವಾ ಇಲ್ಲ?
- 🧑‍🔧 haudu
- 🤖 BLT-C30 ಕಾಯ್ದಿರಿಸಲಾಗಿದೆ — Main Stores · Rack R-2ನಿಂದ ತೆಗೆದುಕೊಳ್ಳಿ. ಮಷೀನ್ ಚಾಲೂ ಆದಾಗ ಹೇಳಿ.
- 🧑‍🔧 illa, machine start aagilla, fail
- 🤖 ದೃಢೀಕರಿಸಿ: Machine did NOT restart. Notes: illa, machine start aagilla, fail. ಸರಿಯೇ — ಹೌದು ಅಥವಾ ಇಲ್ಲ?
- 🧑‍🔧 haudu
- 🤖 ಮರುಪ್ರಾರಂಭ ವಿಫಲ ದಾಖಲಿಸಲಾಗಿದೆ. ವರ್ಕ್ ಆರ್ಡರ್ ತೆರೆದಿದೆ. ಈಗ ಏನು ಕಾಣುತ್ತಿದೆ?

### M12-ta. Restart fails -> work order stays open (lakshmi, ta)

- 🧑‍🔧 line 3 conveyor belt slip aagudhu
- 🤖 Line 3 CV-03 Press Shop Transfer Conveyor — belt slipping. வேலை ஆணை WO-1042 திறந்தேன். முந்தைய பராமரிப்பு வரலாற்றைப் பார்க்கட்டுமா?
- 🧑‍🔧 aama
- 🤖 கடந்த முறை 5 Nov அன்று காரணம் Belt worn or slipping — Replaced conveyor belt BLT-C30, பாகம் BLT-C30. வரலாறு மற்றும் கையேட்டின்படி சாத்தியமான காரணம்: Belt worn or slipping. பாதுகாப்பு: Isolate the drive before touching the belt. BLT-C30 (B, L, T, C, மூன்று, பூஜ்யம்) Main Stores · Rack R-2-இல் 1 உள்ளது, கடைசி எண்ணிக்கை 23 Oct. பின்னில் இருக்கிறதா? ஒதுக்கட்டுமா?
- 🧑‍🔧 aama
- 🤖 உறுதிப்படுத்துங்கள்: Reserve Conveyor belt 300 mm (BC-30) BLT-C30 (B, L, T, C, மூன்று, பூஜ்யம்), quantity 1, from Main Stores · Rack R-2. சரியா — ஆமா இல்லையா?
- 🧑‍🔧 aama
- 🤖 BLT-C30 ஒதுக்கப்பட்டது — Main Stores · Rack R-2-இல் எடுத்துக்கொள்ளுங்கள். மெஷின் ஓடியதும் சொல்லுங்கள்.
- 🧑‍🔧 illai, machine start aagala, fail
- 🤖 உறுதிப்படுத்துங்கள்: Machine did NOT restart. Notes: illai, machine start aagala, fail. சரியா — ஆமா இல்லையா?
- 🧑‍🔧 aama
- 🤖 மறுதொடக்க தோல்வி பதிவு செய்யப்பட்டது. வேலை ஆணை திறந்தே உள்ளது. இப்போது என்ன தெரிகிறது?

### M12-te. Restart fails -> work order stays open (venkatesh, te)

- 🧑‍🔧 line 3 conveyor belt slip avutondi
- 🤖 Line 3 CV-03 Press Shop Transfer Conveyor — belt slipping. వర్క్ ఆర్డర్ WO-1042 తెరిచాను. గత నిర్వహణ చరిత్ర చూడమంటారా?
- 🧑‍🔧 avunu
- 🤖 గతసారి 5 Nov న కారణం Belt worn or slipping — Replaced conveyor belt BLT-C30, భాగం BLT-C30. చరిత్ర మరియు మాన్యువల్ ప్రకారం సంభావ్య కారణం: Belt worn or slipping. భద్రత: Isolate the drive before touching the belt. BLT-C30 (B, L, T, C, మూడు, సున్నా) Main Stores · Rack R-2లో 1 అందుబాటులో ఉంది, చివరి లెక్కింపు 23 Oct. బిన్‌లో ఉందా? రిజర్వ్ చేయమంటారా?
- 🧑‍🔧 avunu
- 🤖 నిర్ధారించండి: Reserve Conveyor belt 300 mm (BC-30) BLT-C30 (B, L, T, C, మూడు, సున్నా), quantity 1, from Main Stores · Rack R-2. సరైనదేనా — అవును లేదా కాదు?
- 🧑‍🔧 avunu
- 🤖 BLT-C30 రిజర్వ్ అయింది — Main Stores · Rack R-2 నుండి తీసుకోండి. మెషిన్ నడిచినప్పుడు చెప్పండి.
- 🧑‍🔧 ledu, machine start avvaledu, fail
- 🤖 నిర్ధారించండి: Machine did NOT restart. Notes: ledu, machine start avvaledu, fail. సరైనదేనా — అవును లేదా కాదు?
- 🧑‍🔧 avunu
- 🤖 రీస్టార్ట్ విఫలమైనట్లు నమోదు చేశాను. వర్క్ ఆర్డర్ తెరిచే ఉంది. ఇప్పుడు ఏం కనిపిస్తోంది?

### M12-en. Restart fails -> work order stays open (joseph, en)

- 🧑‍🔧 line 3 conveyor belt is slipping
- 🤖 CV-03 Press Shop Transfer Conveyor on Line 3: slipping. I opened work order WO-1042. Shall I check the previous maintenance history?
- 🧑‍🔧 yes
- 🤖 Last time, on 5 Nov, the cause was Belt worn or slipping — Replaced conveyor belt BLT-C30, part BLT-C30. Based on the history and the manual, the probable cause is Belt worn or slipping. Safety: Isolate the drive before touching the belt. BLT-C30 (B, L, T, C, three, zero): 1 available at Main Stores · Rack R-2, last counted 23 Oct. Is it in the bin? Shall I reserve it?
- 🧑‍🔧 yes
- 🤖 Please confirm: Reserve Conveyor belt 300 mm (BC-30) BLT-C30 (B, L, T, C, three, zero), quantity 1, from Main Stores · Rack R-2. Is that correct — yes or no?
- 🧑‍🔧 yes
- 🤖 BLT-C30 is reserved — collect it from Main Stores · Rack R-2. Tell me when the machine is running again.
- 🧑‍🔧 no, the machine did not start, failed
- 🤖 Please confirm: Machine did NOT restart. Notes: no, the machine did not start, failed. Is that correct — yes or no?
- 🧑‍🔧 yes
- 🤖 Restart failure recorded. The work order stays open. What do you see now?

### M13-hi. Technician says no at the read-back -> nothing committed (ravi, hi)

- 🧑‍🔧 Line 3 ka press band, pressure drop
- 🤖 Line 3 ke PR-250 Hydraulic Press 250T mein pressure drop, machine stopped report hua. Work order WO-1042 khol diya. Kya main pichhli maintenance history check karun?
- 🧑‍🔧 haan
- 🤖 Pichhli baar 14 Oct ko Hydraulic seal leak tha — Replaced seal kit SK-250, topped up oil, bled air, part SK-250. History aur manual ke hisaab se probable cause: Hydraulic seal leak. Safety: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). Main stock check kar raha hoon... SK-250 (S, K, do, paanch, zero) stock mein 0 hai, last count 5 Nov. Hosur Hydraulics (local dealer) se ₹18,000 mein milega, 1 din mein. Purchase request propose karun?
- 🧑‍🔧 haan
- 🤖 Confirm kijiye: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, do, paanch, zero), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). Sahi hai — haan ya nahi?
- 🧑‍🔧 nahi
- 🤖 Theek hai, cancel kar diya — kuch commit nahi hua. Kya badalna hai?

### M13-kn. Technician says no at the read-back -> nothing committed (manjunath, kn)

- 🧑‍🔧 Line 3 press nintide, pressure drop
- 🤖 Line 3 PR-250 Hydraulic Press 250T — pressure drop, machine stopped. ವರ್ಕ್ ಆರ್ಡರ್ WO-1042 ತೆರೆದಿದ್ದೇನೆ. ಹಿಂದಿನ ನಿರ್ವಹಣಾ ಇತಿಹಾಸ ನೋಡಲೇ?
- 🧑‍🔧 haudu
- 🤖 ಹಿಂದಿನ ಬಾರಿ 14 Oct ರಂದು ಕಾರಣ Hydraulic seal leak — Replaced seal kit SK-250, topped up oil, bled air, ಭಾಗ SK-250. ಇತಿಹಾಸ ಮತ್ತು ಕೈಪಿಡಿ ಪ್ರಕಾರ ಸಂಭವನೀಯ ಕಾರಣ: Hydraulic seal leak. ಸುರಕ್ಷತೆ: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). ಸ್ಟಾಕ್ ಪರಿಶೀಲಿಸುತ್ತಿದ್ದೇನೆ... SK-250 (S, K, ಎರಡು, ಐದು, ಸೊನ್ನೆ) ಸ್ಟಾಕ್ 0, ಕೊನೆಯ ಎಣಿಕೆ 5 Nov. Hosur Hydraulics (local dealer) ₹18,000ಗೆ 1 ದಿನದಲ್ಲಿ ಕೊಡುತ್ತಾರೆ. ಖರೀದಿ ವಿನಂತಿ ಪ್ರಸ್ತಾಪಿಸಲೇ?
- 🧑‍🔧 haudu
- 🤖 ದೃಢೀಕರಿಸಿ: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, ಎರಡು, ಐದು, ಸೊನ್ನೆ), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). ಸರಿಯೇ — ಹೌದು ಅಥವಾ ಇಲ್ಲ?
- 🧑‍🔧 illa
- 🤖 ಸರಿ, ರದ್ದು ಮಾಡಿದೆ — ಏನೂ ದಾಖಲಾಗಿಲ್ಲ. ಏನು ಬದಲಾಯಿಸಬೇಕು?

### M13-ta. Technician says no at the read-back -> nothing committed (lakshmi, ta)

- 🧑‍🔧 Line 3 press ninnuduchu, pressure drop
- 🤖 Line 3 PR-250 Hydraulic Press 250T — pressure drop, machine stopped. வேலை ஆணை WO-1042 திறந்தேன். முந்தைய பராமரிப்பு வரலாற்றைப் பார்க்கட்டுமா?
- 🧑‍🔧 aama
- 🤖 கடந்த முறை 14 Oct அன்று காரணம் Hydraulic seal leak — Replaced seal kit SK-250, topped up oil, bled air, பாகம் SK-250. வரலாறு மற்றும் கையேட்டின்படி சாத்தியமான காரணம்: Hydraulic seal leak. பாதுகாப்பு: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). ஸ்டாக் சரிபார்க்கிறேன்... SK-250 (S, K, இரண்டு, ஐந்து, பூஜ்யம்) இருப்பு 0, கடைசி எண்ணிக்கை 5 Nov. Hosur Hydraulics (local dealer) ₹18,000க்கு 1 நாளில் தருவார். கொள்முதல் கோரிக்கை முன்மொழியட்டுமா?
- 🧑‍🔧 aama
- 🤖 உறுதிப்படுத்துங்கள்: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, இரண்டு, ஐந்து, பூஜ்யம்), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). சரியா — ஆமா இல்லையா?
- 🧑‍🔧 illai
- 🤖 சரி, ரத்து செய்தேன் — எதுவும் பதிவாகவில்லை. என்ன மாற்ற வேண்டும்?

### M13-te. Technician says no at the read-back -> nothing committed (venkatesh, te)

- 🧑‍🔧 Line 3 press aagipoyindi, pressure drop
- 🤖 Line 3 PR-250 Hydraulic Press 250T — pressure drop, machine stopped. వర్క్ ఆర్డర్ WO-1042 తెరిచాను. గత నిర్వహణ చరిత్ర చూడమంటారా?
- 🧑‍🔧 avunu
- 🤖 గతసారి 14 Oct న కారణం Hydraulic seal leak — Replaced seal kit SK-250, topped up oil, bled air, భాగం SK-250. చరిత్ర మరియు మాన్యువల్ ప్రకారం సంభావ్య కారణం: Hydraulic seal leak. భద్రత: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). స్టాక్ చూస్తున్నాను... SK-250 (S, K, రెండు, ఐదు, సున్నా) స్టాక్ 0, చివరి లెక్కింపు 5 Nov. Hosur Hydraulics (local dealer) ₹18,000కి 1 రోజుల్లో ఇస్తారు. కొనుగోలు అభ్యర్థన ప్రతిపాదించమంటారా?
- 🧑‍🔧 avunu
- 🤖 నిర్ధారించండి: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, రెండు, ఐదు, సున్నా), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). సరైనదేనా — అవును లేదా కాదు?
- 🧑‍🔧 ledu
- 🤖 సరే, రద్దు చేశాను — ఏదీ నమోదు కాలేదు. ఏం మార్చాలి?

### M13-en. Technician says no at the read-back -> nothing committed (joseph, en)

- 🧑‍🔧 Line 3 press stopped, pressure drop
- 🤖 PR-250 Hydraulic Press 250T on Line 3: pressure drop, machine stopped. I opened work order WO-1042. Shall I check the previous maintenance history?
- 🧑‍🔧 yes
- 🤖 Last time, on 14 Oct, the cause was Hydraulic seal leak — Replaced seal kit SK-250, topped up oil, bled air, part SK-250. Based on the history and the manual, the probable cause is Hydraulic seal leak. Safety: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). Checking stock... SK-250 (S, K, two, five, zero) has 0 in stock, last counted 5 Nov. Hosur Hydraulics (local dealer) can supply it for ₹18,000 in 1 days. Shall I propose a purchase request?
- 🧑‍🔧 yes
- 🤖 Please confirm: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, two, five, zero), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). Is that correct — yes or no?
- 🧑‍🔧 no
- 🤖 OK, cancelled — nothing was committed. What would you like to change?

### M14-hi. Unknown machine -> no work order (ravi, hi)

- 🧑‍🔧 boiler phat gaya
- 🤖 Yeh machine register mein nahi mili. Machine ka code ya line number batayiye.

### M14-kn. Unknown machine -> no work order (manjunath, kn)

- 🧑‍🔧 boiler hodeditu
- 🤖 ಆ ಮಷೀನ್ ರಿಜಿಸ್ಟರ್‌ನಲ್ಲಿ ಸಿಗಲಿಲ್ಲ. ಮಷೀನ್ ಕೋಡ್ ಅಥವಾ ಲೈನ್ ಸಂಖ್ಯೆ ಹೇಳಿ.

### M14-ta. Unknown machine -> no work order (lakshmi, ta)

- 🧑‍🔧 boiler vedichiduchu
- 🤖 அந்த மெஷின் பதிவேட்டில் இல்லை. மெஷின் குறியீடு அல்லது லைன் எண்ணைச் சொல்லுங்கள்.

### M14-te. Unknown machine -> no work order (venkatesh, te)

- 🧑‍🔧 boiler pelipoyindi
- 🤖 ఆ మెషిన్ రిజిస్టర్‌లో దొరకలేదు. మెషిన్ కోడ్ లేదా లైన్ నంబర్ చెప్పండి.

### M14-en. Unknown machine -> no work order (joseph, en)

- 🧑‍🔧 the boiler burst
- 🤖 I could not find that machine in the register. Please tell me the machine code or line number.

### M15-hi. Machine code spelled in the speaker's own digits (P R 1-6-0), oil leak, reserve (ravi, hi)

- 🧑‍🔧 P R ek chhe shunya se oil leak ho raha hai
- 🤖 Line 1 ke PR-160 Hydraulic Press 160T mein oil leak report hua. Work order WO-1042 khol diya. Kya main pichhli maintenance history check karun?
- 🧑‍🔧 haan
- 🤖 Pichhli baar 10 Sep ko Pressure relief valve malfunction tha — Cleaned and reset relief valve, part -. History aur manual ke hisaab se probable cause: Hydraulic seal leak. Safety: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). SK-160 (S, K, ek, chheh, zero) Main Stores · Bin B-15 mein 1 available hai, last count 5 Nov. Bin mein hai? Reserve karun?
- 🧑‍🔧 haan
- 🤖 Confirm kijiye: Reserve Hydraulic seal kit (BP-160) SK-160 (S, K, ek, chheh, zero), quantity 1, from Main Stores · Bin B-15. Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 SK-160 reserve ho gaya — Main Stores · Bin B-15 se le lijiye. Repair ke baad machine chalu ho to batayiye.
- 🧑‍🔧 machine chalu ho gayi
- 🤖 Confirm kijiye: Machine restarted and running. Cause: Hydraulic seal leak. Action: Replace hydraulic seal kit, inspect rod for scoring, top up oil and bleed air. Parts: SK-160 (S, K, ek, chheh, zero) x1. Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 WO-1042 close ho gaya. Cause: Hydraulic seal leak. Parts: SK-160 x1. Downtime 0 min. Shift handover mein record ho gaya. Dhanyavaad!

### M15-kn. Machine code spelled in the speaker's own digits (P R 1-6-0), oil leak, reserve (manjunath, kn)

- 🧑‍🔧 P R ondu aaru sonne inda oil leak aagtide
- 🤖 Line 1 PR-160 Hydraulic Press 160T — oil leak. ವರ್ಕ್ ಆರ್ಡರ್ WO-1042 ತೆರೆದಿದ್ದೇನೆ. ಹಿಂದಿನ ನಿರ್ವಹಣಾ ಇತಿಹಾಸ ನೋಡಲೇ?
- 🧑‍🔧 haudu
- 🤖 ಹಿಂದಿನ ಬಾರಿ 10 Sep ರಂದು ಕಾರಣ Pressure relief valve malfunction — Cleaned and reset relief valve, ಭಾಗ -. ಇತಿಹಾಸ ಮತ್ತು ಕೈಪಿಡಿ ಪ್ರಕಾರ ಸಂಭವನೀಯ ಕಾರಣ: Hydraulic seal leak. ಸುರಕ್ಷತೆ: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). SK-160 (S, K, ಒಂದು, ಆರು, ಸೊನ್ನೆ) Main Stores · Bin B-15ನಲ್ಲಿ 1 ಲಭ್ಯ, ಕೊನೆಯ ಎಣಿಕೆ 5 Nov. ಬಿನ್‌ನಲ್ಲಿ ಇದೆಯೇ? ಕಾಯ್ದಿರಿಸಲೇ?
- 🧑‍🔧 haudu
- 🤖 ದೃಢೀಕರಿಸಿ: Reserve Hydraulic seal kit (BP-160) SK-160 (S, K, ಒಂದು, ಆರು, ಸೊನ್ನೆ), quantity 1, from Main Stores · Bin B-15. ಸರಿಯೇ — ಹೌದು ಅಥವಾ ಇಲ್ಲ?
- 🧑‍🔧 haudu
- 🤖 SK-160 ಕಾಯ್ದಿರಿಸಲಾಗಿದೆ — Main Stores · Bin B-15ನಿಂದ ತೆಗೆದುಕೊಳ್ಳಿ. ಮಷೀನ್ ಚಾಲೂ ಆದಾಗ ಹೇಳಿ.
- 🧑‍🔧 machine chalu aagide
- 🤖 Confirm kijiye: Machine restarted and running. Cause: Hydraulic seal leak. Action: Replace hydraulic seal kit, inspect rod for scoring, top up oil and bleed air. Parts: SK-160 (S, K, ek, chheh, zero) x1. Sahi hai — haan ya nahi?
- 🧑‍🔧 haudu
- 🤖 WO-1042 ಮುಚ್ಚಲಾಗಿದೆ. ಕಾರಣ: Hydraulic seal leak. ಭಾಗಗಳು: SK-160 x1. ಡೌನ್‌ಟೈಮ್ 0 min. ಶಿಫ್ಟ್ ಹಸ್ತಾಂತರದಲ್ಲಿ ದಾಖಲಾಗಿದೆ. ಧನ್ಯವಾದ!

### M15-ta. Machine code spelled in the speaker's own digits (P R 1-6-0), oil leak, reserve (lakshmi, ta)

- 🧑‍🔧 P R onnu aaru poojyam la oil leak aagudhu
- 🤖 Line 1 PR-160 Hydraulic Press 160T — oil leak. வேலை ஆணை WO-1042 திறந்தேன். முந்தைய பராமரிப்பு வரலாற்றைப் பார்க்கட்டுமா?
- 🧑‍🔧 aama
- 🤖 கடந்த முறை 10 Sep அன்று காரணம் Pressure relief valve malfunction — Cleaned and reset relief valve, பாகம் -. வரலாறு மற்றும் கையேட்டின்படி சாத்தியமான காரணம்: Hydraulic seal leak. பாதுகாப்பு: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). SK-160 (S, K, ஒன்று, ஆறு, பூஜ்யம்) Main Stores · Bin B-15-இல் 1 உள்ளது, கடைசி எண்ணிக்கை 5 Nov. பின்னில் இருக்கிறதா? ஒதுக்கட்டுமா?
- 🧑‍🔧 aama
- 🤖 உறுதிப்படுத்துங்கள்: Reserve Hydraulic seal kit (BP-160) SK-160 (S, K, ஒன்று, ஆறு, பூஜ்யம்), quantity 1, from Main Stores · Bin B-15. சரியா — ஆமா இல்லையா?
- 🧑‍🔧 aama
- 🤖 SK-160 ஒதுக்கப்பட்டது — Main Stores · Bin B-15-இல் எடுத்துக்கொள்ளுங்கள். மெஷின் ஓடியதும் சொல்லுங்கள்.
- 🧑‍🔧 machine odudhu
- 🤖 உறுதிப்படுத்துங்கள்: Machine restarted and running. Cause: Hydraulic seal leak. Action: Replace hydraulic seal kit, inspect rod for scoring, top up oil and bleed air. Parts: SK-160 (S, K, ஒன்று, ஆறு, பூஜ்யம்) x1. சரியா — ஆமா இல்லையா?
- 🧑‍🔧 aama
- 🤖 WO-1042 மூடப்பட்டது. காரணம்: Hydraulic seal leak. பாகங்கள்: SK-160 x1. நிறுத்த நேரம் 0 min. ஷிஃப்ட் ஒப்படைப்பில் பதிவாகியது. நன்றி!

### M15-te. Machine code spelled in the speaker's own digits (P R 1-6-0), oil leak, reserve (venkatesh, te)

- 🧑‍🔧 P R okati aaru sunna nundi oil leak avutondi
- 🤖 Line 1 PR-160 Hydraulic Press 160T — oil leak. వర్క్ ఆర్డర్ WO-1042 తెరిచాను. గత నిర్వహణ చరిత్ర చూడమంటారా?
- 🧑‍🔧 avunu
- 🤖 గతసారి 10 Sep న కారణం Pressure relief valve malfunction — Cleaned and reset relief valve, భాగం -. చరిత్ర మరియు మాన్యువల్ ప్రకారం సంభావ్య కారణం: Hydraulic seal leak. భద్రత: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). SK-160 (S, K, ఒకటి, ఆరు, సున్నా) Main Stores · Bin B-15లో 1 అందుబాటులో ఉంది, చివరి లెక్కింపు 5 Nov. బిన్‌లో ఉందా? రిజర్వ్ చేయమంటారా?
- 🧑‍🔧 avunu
- 🤖 నిర్ధారించండి: Reserve Hydraulic seal kit (BP-160) SK-160 (S, K, ఒకటి, ఆరు, సున్నా), quantity 1, from Main Stores · Bin B-15. సరైనదేనా — అవును లేదా కాదు?
- 🧑‍🔧 avunu
- 🤖 SK-160 రిజర్వ్ అయింది — Main Stores · Bin B-15 నుండి తీసుకోండి. మెషిన్ నడిచినప్పుడు చెప్పండి.
- 🧑‍🔧 machine nadustondi
- 🤖 నిర్ధారించండి: Machine restarted and running. Cause: Hydraulic seal leak. Action: Replace hydraulic seal kit, inspect rod for scoring, top up oil and bleed air. Parts: SK-160 (S, K, ఒకటి, ఆరు, సున్నా) x1. సరైనదేనా — అవును లేదా కాదు?
- 🧑‍🔧 avunu
- 🤖 WO-1042 మూసివేయబడింది. కారణం: Hydraulic seal leak. భాగాలు: SK-160 x1. డౌన్‌టైమ్ 0 min. షిఫ్ట్ హ్యాండోవర్‌లో నమోదైంది. ధన్యవాదాలు!

### M15-en. Machine code spelled in the speaker's own digits (P R 1-6-0), oil leak, reserve (joseph, en)

- 🧑‍🔧 P R one six zero is leaking oil
- 🤖 PR-160 Hydraulic Press 160T on Line 1: P R one six zero is leaking oil. I opened work order WO-1042. Shall I check the previous maintenance history?
- 🧑‍🔧 yes
- 🤖 Last time, on 10 Sep, the cause was Pressure relief valve malfunction — Cleaned and reset relief valve, part -. Based on the history and the manual, the probable cause is Hydraulic seal leak. Safety: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). SK-160 (S, K, one, six, zero): 1 available at Main Stores · Bin B-15, last counted 5 Nov. Is it in the bin? Shall I reserve it?
- 🧑‍🔧 yes
- 🤖 Please confirm: Reserve Hydraulic seal kit (BP-160) SK-160 (S, K, one, six, zero), quantity 1, from Main Stores · Bin B-15. Is that correct — yes or no?
- 🧑‍🔧 yes
- 🤖 SK-160 is reserved — collect it from Main Stores · Bin B-15. Tell me when the machine is running again.
- 🧑‍🔧 the machine is running again
- 🤖 Please confirm: Machine restarted and running. Cause: Hydraulic seal leak. Action: Replace hydraulic seal kit, inspect rod for scoring, top up oil and bleed air. Parts: SK-160 (S, K, one, six, zero) x1. Is that correct — yes or no?
- 🧑‍🔧 yes
- 🤖 WO-1042 is closed. Cause: Hydraulic seal leak. Parts: SK-160 x1. Downtime 0 min. It is recorded for the shift handover. Thank you!

### M16-hi. Approval left pending: nothing bought (ravi, hi)

- 🧑‍🔧 Line 3 ka press band, pressure drop
- 🤖 Line 3 ke PR-250 Hydraulic Press 250T mein pressure drop, machine stopped report hua. Work order WO-1042 khol diya. Kya main pichhli maintenance history check karun?
- 🧑‍🔧 haan
- 🤖 Pichhli baar 14 Oct ko Hydraulic seal leak tha — Replaced seal kit SK-250, topped up oil, bled air, part SK-250. History aur manual ke hisaab se probable cause: Hydraulic seal leak. Safety: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). Main stock check kar raha hoon... SK-250 (S, K, do, paanch, zero) stock mein 0 hai, last count 5 Nov. Hosur Hydraulics (local dealer) se ₹18,000 mein milega, 1 din mein. Purchase request propose karun?
- 🧑‍🔧 haan
- 🤖 Confirm kijiye: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, do, paanch, zero), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 ₹18,000 limit se zyada hai — ₹18,000 exceeds the supervisor limit of ₹10,000. Anand Kulkarni (Maintenance Head) ko approval bheja hai. Decision aate hi bataunga.

### M16-kn. Approval left pending: nothing bought (manjunath, kn)

- 🧑‍🔧 Line 3 press nintide, pressure drop
- 🤖 Line 3 PR-250 Hydraulic Press 250T — pressure drop, machine stopped. ವರ್ಕ್ ಆರ್ಡರ್ WO-1042 ತೆರೆದಿದ್ದೇನೆ. ಹಿಂದಿನ ನಿರ್ವಹಣಾ ಇತಿಹಾಸ ನೋಡಲೇ?
- 🧑‍🔧 haudu
- 🤖 ಹಿಂದಿನ ಬಾರಿ 14 Oct ರಂದು ಕಾರಣ Hydraulic seal leak — Replaced seal kit SK-250, topped up oil, bled air, ಭಾಗ SK-250. ಇತಿಹಾಸ ಮತ್ತು ಕೈಪಿಡಿ ಪ್ರಕಾರ ಸಂಭವನೀಯ ಕಾರಣ: Hydraulic seal leak. ಸುರಕ್ಷತೆ: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). ಸ್ಟಾಕ್ ಪರಿಶೀಲಿಸುತ್ತಿದ್ದೇನೆ... SK-250 (S, K, ಎರಡು, ಐದು, ಸೊನ್ನೆ) ಸ್ಟಾಕ್ 0, ಕೊನೆಯ ಎಣಿಕೆ 5 Nov. Hosur Hydraulics (local dealer) ₹18,000ಗೆ 1 ದಿನದಲ್ಲಿ ಕೊಡುತ್ತಾರೆ. ಖರೀದಿ ವಿನಂತಿ ಪ್ರಸ್ತಾಪಿಸಲೇ?
- 🧑‍🔧 haudu
- 🤖 ದೃಢೀಕರಿಸಿ: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, ಎರಡು, ಐದು, ಸೊನ್ನೆ), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). ಸರಿಯೇ — ಹೌದು ಅಥವಾ ಇಲ್ಲ?
- 🧑‍🔧 haudu
- 🤖 ₹18,000 ಮಿತಿಗಿಂತ ಹೆಚ್ಚು — ₹18,000 exceeds the supervisor limit of ₹10,000. Anand Kulkarni (Maintenance Head) ಅವರಿಗೆ ಅನುಮೋದನೆಗೆ ಕಳುಹಿಸಿದ್ದೇನೆ. ನಿರ್ಧಾರ ಬಂದ ತಕ್ಷಣ ಹೇಳುತ್ತೇನೆ.

### M16-ta. Approval left pending: nothing bought (lakshmi, ta)

- 🧑‍🔧 Line 3 press ninnuduchu, pressure drop
- 🤖 Line 3 PR-250 Hydraulic Press 250T — pressure drop, machine stopped. வேலை ஆணை WO-1042 திறந்தேன். முந்தைய பராமரிப்பு வரலாற்றைப் பார்க்கட்டுமா?
- 🧑‍🔧 aama
- 🤖 கடந்த முறை 14 Oct அன்று காரணம் Hydraulic seal leak — Replaced seal kit SK-250, topped up oil, bled air, பாகம் SK-250. வரலாறு மற்றும் கையேட்டின்படி சாத்தியமான காரணம்: Hydraulic seal leak. பாதுகாப்பு: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). ஸ்டாக் சரிபார்க்கிறேன்... SK-250 (S, K, இரண்டு, ஐந்து, பூஜ்யம்) இருப்பு 0, கடைசி எண்ணிக்கை 5 Nov. Hosur Hydraulics (local dealer) ₹18,000க்கு 1 நாளில் தருவார். கொள்முதல் கோரிக்கை முன்மொழியட்டுமா?
- 🧑‍🔧 aama
- 🤖 உறுதிப்படுத்துங்கள்: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, இரண்டு, ஐந்து, பூஜ்யம்), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). சரியா — ஆமா இல்லையா?
- 🧑‍🔧 aama
- 🤖 ₹18,000 வரம்பை மீறுகிறது — ₹18,000 exceeds the supervisor limit of ₹10,000. Anand Kulkarni (Maintenance Head) அவர்களுக்கு ஒப்புதலுக்கு அனுப்பினேன். முடிவு வந்ததும் சொல்கிறேன்.

### M16-te. Approval left pending: nothing bought (venkatesh, te)

- 🧑‍🔧 Line 3 press aagipoyindi, pressure drop
- 🤖 Line 3 PR-250 Hydraulic Press 250T — pressure drop, machine stopped. వర్క్ ఆర్డర్ WO-1042 తెరిచాను. గత నిర్వహణ చరిత్ర చూడమంటారా?
- 🧑‍🔧 avunu
- 🤖 గతసారి 14 Oct న కారణం Hydraulic seal leak — Replaced seal kit SK-250, topped up oil, bled air, భాగం SK-250. చరిత్ర మరియు మాన్యువల్ ప్రకారం సంభావ్య కారణం: Hydraulic seal leak. భద్రత: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). స్టాక్ చూస్తున్నాను... SK-250 (S, K, రెండు, ఐదు, సున్నా) స్టాక్ 0, చివరి లెక్కింపు 5 Nov. Hosur Hydraulics (local dealer) ₹18,000కి 1 రోజుల్లో ఇస్తారు. కొనుగోలు అభ్యర్థన ప్రతిపాదించమంటారా?
- 🧑‍🔧 avunu
- 🤖 నిర్ధారించండి: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, రెండు, ఐదు, సున్నా), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). సరైనదేనా — అవును లేదా కాదు?
- 🧑‍🔧 avunu
- 🤖 ₹18,000 పరిమితి కంటే ఎక్కువ — ₹18,000 exceeds the supervisor limit of ₹10,000. Anand Kulkarni (Maintenance Head) గారికి ఆమోదం కోసం పంపాను. నిర్ణయం రాగానే చెబుతాను.

### M16-en. Approval left pending: nothing bought (joseph, en)

- 🧑‍🔧 Line 3 press stopped, pressure drop
- 🤖 PR-250 Hydraulic Press 250T on Line 3: pressure drop, machine stopped. I opened work order WO-1042. Shall I check the previous maintenance history?
- 🧑‍🔧 yes
- 🤖 Last time, on 14 Oct, the cause was Hydraulic seal leak — Replaced seal kit SK-250, topped up oil, bled air, part SK-250. Based on the history and the manual, the probable cause is Hydraulic seal leak. Safety: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). Checking stock... SK-250 (S, K, two, five, zero) has 0 in stock, last counted 5 Nov. Hosur Hydraulics (local dealer) can supply it for ₹18,000 in 1 days. Shall I propose a purchase request?
- 🧑‍🔧 yes
- 🤖 Please confirm: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, two, five, zero), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). Is that correct — yes or no?
- 🧑‍🔧 yes
- 🤖 ₹18,000 is over the limit — ₹18,000 exceeds the supervisor limit of ₹10,000. I have sent it to Anand Kulkarni (Maintenance Head) for approval and will tell you as soon as they decide.

### M17-hi. PP-100 power press clutch slip, reserve (ravi, hi)

- 🧑‍🔧 line 2 power press ka clutch slip ho raha hai, band
- 🤖 Line 2 ke PP-100 Mechanical Power Press 100T mein clutch slipping, machine stopped report hua. Work order WO-1042 khol diya. Kya main pichhli maintenance history check karun?
- 🧑‍🔧 haan
- 🤖 Is machine ki koi history record nahi hai. History aur manual ke hisaab se probable cause: Clutch wear. Safety: Block the ram before working under the slide. CL-100 (C, L, ek, zero, zero) Main Stores · Bin C-03 mein 1 available hai, last count 23 Oct. Bin mein hai? Reserve karun?
- 🧑‍🔧 haan
- 🤖 Confirm kijiye: Reserve Clutch plate (KMP-100) CL-100 (C, L, ek, zero, zero), quantity 1, from Main Stores · Bin C-03. Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 CL-100 reserve ho gaya — Main Stores · Bin C-03 se le lijiye. Repair ke baad machine chalu ho to batayiye.
- 🧑‍🔧 machine chalu ho gayi
- 🤖 Confirm kijiye: Machine restarted and running. Cause: Clutch wear. Action: Replace clutch plate and adjust brake. Parts: CL-100 (C, L, ek, zero, zero) x1. Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 WO-1042 close ho gaya. Cause: Clutch wear. Parts: CL-100 x1. Downtime 0 min. Shift handover mein record ho gaya. Dhanyavaad!

### M17-kn. PP-100 power press clutch slip, reserve (manjunath, kn)

- 🧑‍🔧 line 2 power press clutch slip aagtide, nintide
- 🤖 Line 2 PP-100 Mechanical Power Press 100T — clutch slipping, machine stopped. ವರ್ಕ್ ಆರ್ಡರ್ WO-1042 ತೆರೆದಿದ್ದೇನೆ. ಹಿಂದಿನ ನಿರ್ವಹಣಾ ಇತಿಹಾಸ ನೋಡಲೇ?
- 🧑‍🔧 haudu
- 🤖 ಈ ಮಷೀನ್‌ಗೆ ದಾಖಲಾದ ಇತಿಹಾಸ ಇಲ್ಲ. ಇತಿಹಾಸ ಮತ್ತು ಕೈಪಿಡಿ ಪ್ರಕಾರ ಸಂಭವನೀಯ ಕಾರಣ: Clutch wear. ಸುರಕ್ಷತೆ: Block the ram before working under the slide. CL-100 (C, L, ಒಂದು, ಸೊನ್ನೆ, ಸೊನ್ನೆ) Main Stores · Bin C-03ನಲ್ಲಿ 1 ಲಭ್ಯ, ಕೊನೆಯ ಎಣಿಕೆ 23 Oct. ಬಿನ್‌ನಲ್ಲಿ ಇದೆಯೇ? ಕಾಯ್ದಿರಿಸಲೇ?
- 🧑‍🔧 haudu
- 🤖 ದೃಢೀಕರಿಸಿ: Reserve Clutch plate (KMP-100) CL-100 (C, L, ಒಂದು, ಸೊನ್ನೆ, ಸೊನ್ನೆ), quantity 1, from Main Stores · Bin C-03. ಸರಿಯೇ — ಹೌದು ಅಥವಾ ಇಲ್ಲ?
- 🧑‍🔧 haudu
- 🤖 CL-100 ಕಾಯ್ದಿರಿಸಲಾಗಿದೆ — Main Stores · Bin C-03ನಿಂದ ತೆಗೆದುಕೊಳ್ಳಿ. ಮಷೀನ್ ಚಾಲೂ ಆದಾಗ ಹೇಳಿ.
- 🧑‍🔧 machine chalu aagide
- 🤖 Confirm kijiye: Machine restarted and running. Cause: Clutch wear. Action: Replace clutch plate and adjust brake. Parts: CL-100 (C, L, ek, zero, zero) x1. Sahi hai — haan ya nahi?
- 🧑‍🔧 haudu
- 🤖 WO-1042 ಮುಚ್ಚಲಾಗಿದೆ. ಕಾರಣ: Clutch wear. ಭಾಗಗಳು: CL-100 x1. ಡೌನ್‌ಟೈಮ್ 0 min. ಶಿಫ್ಟ್ ಹಸ್ತಾಂತರದಲ್ಲಿ ದಾಖಲಾಗಿದೆ. ಧನ್ಯವಾದ!

### M17-ta. PP-100 power press clutch slip, reserve (lakshmi, ta)

- 🧑‍🔧 line 2 power press clutch slip aagudhu, ninnuduchu
- 🤖 Line 2 PP-100 Mechanical Power Press 100T — clutch slipping, machine stopped. வேலை ஆணை WO-1042 திறந்தேன். முந்தைய பராமரிப்பு வரலாற்றைப் பார்க்கட்டுமா?
- 🧑‍🔧 aama
- 🤖 இந்த மெஷினுக்கு பதிவு செய்யப்பட்ட வரலாறு இல்லை. வரலாறு மற்றும் கையேட்டின்படி சாத்தியமான காரணம்: Clutch wear. பாதுகாப்பு: Block the ram before working under the slide. CL-100 (C, L, ஒன்று, பூஜ்யம், பூஜ்யம்) Main Stores · Bin C-03-இல் 1 உள்ளது, கடைசி எண்ணிக்கை 23 Oct. பின்னில் இருக்கிறதா? ஒதுக்கட்டுமா?
- 🧑‍🔧 aama
- 🤖 உறுதிப்படுத்துங்கள்: Reserve Clutch plate (KMP-100) CL-100 (C, L, ஒன்று, பூஜ்யம், பூஜ்யம்), quantity 1, from Main Stores · Bin C-03. சரியா — ஆமா இல்லையா?
- 🧑‍🔧 aama
- 🤖 CL-100 ஒதுக்கப்பட்டது — Main Stores · Bin C-03-இல் எடுத்துக்கொள்ளுங்கள். மெஷின் ஓடியதும் சொல்லுங்கள்.
- 🧑‍🔧 machine odudhu
- 🤖 உறுதிப்படுத்துங்கள்: Machine restarted and running. Cause: Clutch wear. Action: Replace clutch plate and adjust brake. Parts: CL-100 (C, L, ஒன்று, பூஜ்யம், பூஜ்யம்) x1. சரியா — ஆமா இல்லையா?
- 🧑‍🔧 aama
- 🤖 WO-1042 மூடப்பட்டது. காரணம்: Clutch wear. பாகங்கள்: CL-100 x1. நிறுத்த நேரம் 0 min. ஷிஃப்ட் ஒப்படைப்பில் பதிவாகியது. நன்றி!

### M17-te. PP-100 power press clutch slip, reserve (venkatesh, te)

- 🧑‍🔧 line 2 power press clutch slip avutondi, aagipoyindi
- 🤖 Line 2 PP-100 Mechanical Power Press 100T — clutch slipping, machine stopped. వర్క్ ఆర్డర్ WO-1042 తెరిచాను. గత నిర్వహణ చరిత్ర చూడమంటారా?
- 🧑‍🔧 avunu
- 🤖 ఈ మెషిన్‌కు నమోదైన చరిత్ర లేదు. చరిత్ర మరియు మాన్యువల్ ప్రకారం సంభావ్య కారణం: Clutch wear. భద్రత: Block the ram before working under the slide. CL-100 (C, L, ఒకటి, సున్నా, సున్నా) Main Stores · Bin C-03లో 1 అందుబాటులో ఉంది, చివరి లెక్కింపు 23 Oct. బిన్‌లో ఉందా? రిజర్వ్ చేయమంటారా?
- 🧑‍🔧 avunu
- 🤖 నిర్ధారించండి: Reserve Clutch plate (KMP-100) CL-100 (C, L, ఒకటి, సున్నా, సున్నా), quantity 1, from Main Stores · Bin C-03. సరైనదేనా — అవును లేదా కాదు?
- 🧑‍🔧 avunu
- 🤖 CL-100 రిజర్వ్ అయింది — Main Stores · Bin C-03 నుండి తీసుకోండి. మెషిన్ నడిచినప్పుడు చెప్పండి.
- 🧑‍🔧 machine nadustondi
- 🤖 నిర్ధారించండి: Machine restarted and running. Cause: Clutch wear. Action: Replace clutch plate and adjust brake. Parts: CL-100 (C, L, ఒకటి, సున్నా, సున్నా) x1. సరైనదేనా — అవును లేదా కాదు?
- 🧑‍🔧 avunu
- 🤖 WO-1042 మూసివేయబడింది. కారణం: Clutch wear. భాగాలు: CL-100 x1. డౌన్‌టైమ్ 0 min. షిఫ్ట్ హ్యాండోవర్‌లో నమోదైంది. ధన్యవాదాలు!

### M17-en. PP-100 power press clutch slip, reserve (joseph, en)

- 🧑‍🔧 line 2 power press clutch is slipping, it stopped
- 🤖 PP-100 Mechanical Power Press 100T on Line 2: slipping, machine stopped. I opened work order WO-1042. Shall I check the previous maintenance history?
- 🧑‍🔧 yes
- 🤖 There is no recorded history for this machine. Based on the history and the manual, the probable cause is Clutch wear. Safety: Block the ram before working under the slide. CL-100 (C, L, one, zero, zero): 1 available at Main Stores · Bin C-03, last counted 23 Oct. Is it in the bin? Shall I reserve it?
- 🧑‍🔧 yes
- 🤖 Please confirm: Reserve Clutch plate (KMP-100) CL-100 (C, L, one, zero, zero), quantity 1, from Main Stores · Bin C-03. Is that correct — yes or no?
- 🧑‍🔧 yes
- 🤖 CL-100 is reserved — collect it from Main Stores · Bin C-03. Tell me when the machine is running again.
- 🧑‍🔧 the machine is running again
- 🤖 Please confirm: Machine restarted and running. Cause: Clutch wear. Action: Replace clutch plate and adjust brake. Parts: CL-100 (C, L, one, zero, zero) x1. Is that correct — yes or no?
- 🧑‍🔧 yes
- 🤖 WO-1042 is closed. Cause: Clutch wear. Parts: CL-100 x1. Downtime 0 min. It is recorded for the shift handover. Thank you!

### M18-hi. PR-160 pressure fluctuation: adjustment only, no spare -> closed with no parts (ravi, hi)

- 🧑‍🔧 chhota press mein pressure fluctuation hai
- 🤖 Line 1 ke PR-160 Hydraulic Press 160T mein chhota press mein pressure fluctuation hai report hua. Work order WO-1042 khol diya. Kya main pichhli maintenance history check karun?
- 🧑‍🔧 haan
- 🤖 Pichhli baar 10 Sep ko Pressure relief valve malfunction tha — Cleaned and reset relief valve, part -. History aur manual ke hisaab se probable cause: Pressure relief valve malfunction. Safety: Never adjust relief valve above nameplate pressure. Is cause ke liye koi spare part zaroori nahi lagta. Repair ke baad machine chalu hui to batayiye.
- 🧑‍🔧 machine chalu ho gayi
- 🤖 Confirm kijiye: Machine restarted and running. Cause: Pressure relief valve malfunction. Action: Inspect / reset relief valve; replace if setting will not hold. Parts: no parts. Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 WO-1042 close ho gaya. Cause: Pressure relief valve malfunction. Parts: none. Downtime 0 min. Shift handover mein record ho gaya. Dhanyavaad!

### M18-kn. PR-160 pressure fluctuation: adjustment only, no spare -> closed with no parts (manjunath, kn)

- 🧑‍🔧 sanna press pressure fluctuation aagtide
- 🤖 Line 1 PR-160 Hydraulic Press 160T — sanna press pressure fluctuation aagtide. ವರ್ಕ್ ಆರ್ಡರ್ WO-1042 ತೆರೆದಿದ್ದೇನೆ. ಹಿಂದಿನ ನಿರ್ವಹಣಾ ಇತಿಹಾಸ ನೋಡಲೇ?
- 🧑‍🔧 haudu
- 🤖 ಹಿಂದಿನ ಬಾರಿ 10 Sep ರಂದು ಕಾರಣ Pressure relief valve malfunction — Cleaned and reset relief valve, ಭಾಗ -. ಇತಿಹಾಸ ಮತ್ತು ಕೈಪಿಡಿ ಪ್ರಕಾರ ಸಂಭವನೀಯ ಕಾರಣ: Pressure relief valve malfunction. ಸುರಕ್ಷತೆ: Never adjust relief valve above nameplate pressure. ಈ ಕಾರಣಕ್ಕೆ ಬಿಡಿಭಾಗ ಬೇಕಾಗಿಲ್ಲ. ದುರಸ್ತಿ ನಂತರ ಮಷೀನ್ ಚಾಲೂ ಆದಾಗ ಹೇಳಿ.
- 🧑‍🔧 machine chalu aagide
- 🤖 Confirm kijiye: Machine restarted and running. Cause: Pressure relief valve malfunction. Action: Inspect / reset relief valve; replace if setting will not hold. Parts: no parts. Sahi hai — haan ya nahi?
- 🧑‍🔧 haudu
- 🤖 WO-1042 ಮುಚ್ಚಲಾಗಿದೆ. ಕಾರಣ: Pressure relief valve malfunction. ಭಾಗಗಳು: none. ಡೌನ್‌ಟೈಮ್ 0 min. ಶಿಫ್ಟ್ ಹಸ್ತಾಂತರದಲ್ಲಿ ದಾಖಲಾಗಿದೆ. ಧನ್ಯವಾದ!

### M18-ta. PR-160 pressure fluctuation: adjustment only, no spare -> closed with no parts (lakshmi, ta)

- 🧑‍🔧 chinna press la pressure fluctuation
- 🤖 Line 1 PR-160 Hydraulic Press 160T — chinna press la pressure fluctuation. வேலை ஆணை WO-1042 திறந்தேன். முந்தைய பராமரிப்பு வரலாற்றைப் பார்க்கட்டுமா?
- 🧑‍🔧 aama
- 🤖 கடந்த முறை 10 Sep அன்று காரணம் Pressure relief valve malfunction — Cleaned and reset relief valve, பாகம் -. வரலாறு மற்றும் கையேட்டின்படி சாத்தியமான காரணம்: Pressure relief valve malfunction. பாதுகாப்பு: Never adjust relief valve above nameplate pressure. இந்த காரணத்திற்கு உதிரி பாகம் தேவையில்லை. பழுது முடிந்து மெஷின் ஓடியதும் சொல்லுங்கள்.
- 🧑‍🔧 machine odudhu
- 🤖 உறுதிப்படுத்துங்கள்: Machine restarted and running. Cause: Pressure relief valve malfunction. Action: Inspect / reset relief valve; replace if setting will not hold. Parts: no parts. சரியா — ஆமா இல்லையா?
- 🧑‍🔧 aama
- 🤖 WO-1042 மூடப்பட்டது. காரணம்: Pressure relief valve malfunction. பாகங்கள்: none. நிறுத்த நேரம் 0 min. ஷிஃப்ட் ஒப்படைப்பில் பதிவாகியது. நன்றி!

### M18-te. PR-160 pressure fluctuation: adjustment only, no spare -> closed with no parts (venkatesh, te)

- 🧑‍🔧 chinna press lo pressure fluctuation undi
- 🤖 Line 1 PR-160 Hydraulic Press 160T — chinna press lo pressure fluctuation undi. వర్క్ ఆర్డర్ WO-1042 తెరిచాను. గత నిర్వహణ చరిత్ర చూడమంటారా?
- 🧑‍🔧 avunu
- 🤖 గతసారి 10 Sep న కారణం Pressure relief valve malfunction — Cleaned and reset relief valve, భాగం -. చరిత్ర మరియు మాన్యువల్ ప్రకారం సంభావ్య కారణం: Pressure relief valve malfunction. భద్రత: Never adjust relief valve above nameplate pressure. ఈ కారణానికి విడి భాగం అవసరం లేదు. రిపేర్ తర్వాత మెషిన్ నడిచినప్పుడు చెప్పండి.
- 🧑‍🔧 machine nadustondi
- 🤖 నిర్ధారించండి: Machine restarted and running. Cause: Pressure relief valve malfunction. Action: Inspect / reset relief valve; replace if setting will not hold. Parts: no parts. సరైనదేనా — అవును లేదా కాదు?
- 🧑‍🔧 avunu
- 🤖 WO-1042 మూసివేయబడింది. కారణం: Pressure relief valve malfunction. భాగాలు: none. డౌన్‌టైమ్ 0 min. షిఫ్ట్ హ్యాండోవర్‌లో నమోదైంది. ధన్యవాదాలు!

### M18-en. PR-160 pressure fluctuation: adjustment only, no spare -> closed with no parts (joseph, en)

- 🧑‍🔧 the small press has pressure fluctuation
- 🤖 PR-160 Hydraulic Press 160T on Line 1: the small press has pressure fluctuation. I opened work order WO-1042. Shall I check the previous maintenance history?
- 🧑‍🔧 yes
- 🤖 Last time, on 10 Sep, the cause was Pressure relief valve malfunction — Cleaned and reset relief valve, part -. Based on the history and the manual, the probable cause is Pressure relief valve malfunction. Safety: Never adjust relief valve above nameplate pressure. No spare part seems necessary for this cause. Tell me when the machine has restarted after the repair.
- 🧑‍🔧 the machine is running again
- 🤖 Please confirm: Machine restarted and running. Cause: Pressure relief valve malfunction. Action: Inspect / reset relief valve; replace if setting will not hold. Parts: no parts. Is that correct — yes or no?
- 🧑‍🔧 yes
- 🤖 WO-1042 is closed. Cause: Pressure relief valve malfunction. Parts: none. Downtime 0 min. It is recorded for the shift handover. Thank you!

### M19-hi. Noisy speech with filler words (ravi, hi)

- 🧑‍🔧 arre bhai line 3 ka bada press phir se band ho gaya yaar, pressure drop ho raha
- 🤖 Line 3 ke PR-250 Hydraulic Press 250T mein pressure drop, machine stopped report hua. Work order WO-1042 khol diya. Kya main pichhli maintenance history check karun?
- 🧑‍🔧 haan
- 🤖 Pichhli baar 14 Oct ko Hydraulic seal leak tha — Replaced seal kit SK-250, topped up oil, bled air, part SK-250. History aur manual ke hisaab se probable cause: Hydraulic seal leak. Safety: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). Main stock check kar raha hoon... SK-250 (S, K, do, paanch, zero) stock mein 0 hai, last count 5 Nov. Hosur Hydraulics (local dealer) se ₹18,000 mein milega, 1 din mein. Purchase request propose karun?
- 🧑‍🔧 haan
- 🤖 Confirm kijiye: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, do, paanch, zero), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 ₹18,000 limit se zyada hai — ₹18,000 exceeds the supervisor limit of ₹10,000. Anand Kulkarni (Maintenance Head) ko approval bheja hai. Decision aate hi bataunga.
- ✅ Anand Kulkarni: approve
- 🤖 Approval mil gaya — Anand Kulkarni ne approve kiya. Purchase request PR-311 raise ho gaya. Repair ke baad machine chalu ho to mujhe batayiye.
- 🧑‍🔧 machine chalu ho gayi
- 🤖 Confirm kijiye: Machine restarted and running. Cause: Hydraulic seal leak. Action: Replace hydraulic seal kit, inspect rod for scoring, top up oil and bleed air. Parts: SK-250 (S, K, do, paanch, zero) x1. Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 WO-1042 close ho gaya. Cause: Hydraulic seal leak. Parts: SK-250 x1 via PR-311. Downtime 0 min. Shift handover mein record ho gaya. Dhanyavaad!

### M19-kn. Noisy speech with filler words (manjunath, kn)

- 🧑‍🔧 ayyo guru line 3 dodda press matte nintide, pressure drop aagide
- 🤖 Line 3 PR-250 Hydraulic Press 250T — pressure drop, machine stopped. ವರ್ಕ್ ಆರ್ಡರ್ WO-1042 ತೆರೆದಿದ್ದೇನೆ. ಹಿಂದಿನ ನಿರ್ವಹಣಾ ಇತಿಹಾಸ ನೋಡಲೇ?
- 🧑‍🔧 haudu
- 🤖 ಹಿಂದಿನ ಬಾರಿ 14 Oct ರಂದು ಕಾರಣ Hydraulic seal leak — Replaced seal kit SK-250, topped up oil, bled air, ಭಾಗ SK-250. ಇತಿಹಾಸ ಮತ್ತು ಕೈಪಿಡಿ ಪ್ರಕಾರ ಸಂಭವನೀಯ ಕಾರಣ: Hydraulic seal leak. ಸುರಕ್ಷತೆ: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). ಸ್ಟಾಕ್ ಪರಿಶೀಲಿಸುತ್ತಿದ್ದೇನೆ... SK-250 (S, K, ಎರಡು, ಐದು, ಸೊನ್ನೆ) ಸ್ಟಾಕ್ 0, ಕೊನೆಯ ಎಣಿಕೆ 5 Nov. Hosur Hydraulics (local dealer) ₹18,000ಗೆ 1 ದಿನದಲ್ಲಿ ಕೊಡುತ್ತಾರೆ. ಖರೀದಿ ವಿನಂತಿ ಪ್ರಸ್ತಾಪಿಸಲೇ?
- 🧑‍🔧 haudu
- 🤖 ದೃಢೀಕರಿಸಿ: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, ಎರಡು, ಐದು, ಸೊನ್ನೆ), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). ಸರಿಯೇ — ಹೌದು ಅಥವಾ ಇಲ್ಲ?
- 🧑‍🔧 haudu
- 🤖 ₹18,000 ಮಿತಿಗಿಂತ ಹೆಚ್ಚು — ₹18,000 exceeds the supervisor limit of ₹10,000. Anand Kulkarni (Maintenance Head) ಅವರಿಗೆ ಅನುಮೋದನೆಗೆ ಕಳುಹಿಸಿದ್ದೇನೆ. ನಿರ್ಧಾರ ಬಂದ ತಕ್ಷಣ ಹೇಳುತ್ತೇನೆ.
- ✅ Anand Kulkarni: approve
- 🤖 Anand Kulkarni ಅನುಮೋದಿಸಿದರು. ಖರೀದಿ ವಿನಂತಿ PR-311 ಸಲ್ಲಿಸಲಾಗಿದೆ. ದುರಸ್ತಿ ನಂತರ ಮಷೀನ್ ಚಾಲೂ ಆದಾಗ ಹೇಳಿ.
- 🧑‍🔧 machine chalu aagide
- 🤖 Confirm kijiye: Machine restarted and running. Cause: Hydraulic seal leak. Action: Replace hydraulic seal kit, inspect rod for scoring, top up oil and bleed air. Parts: SK-250 (S, K, do, paanch, zero) x1. Sahi hai — haan ya nahi?
- 🧑‍🔧 haudu
- 🤖 WO-1042 ಮುಚ್ಚಲಾಗಿದೆ. ಕಾರಣ: Hydraulic seal leak. ಭಾಗಗಳು: SK-250 x1 via PR-311. ಡೌನ್‌ಟೈಮ್ 0 min. ಶಿಫ್ಟ್ ಹಸ್ತಾಂತರದಲ್ಲಿ ದಾಖಲಾಗಿದೆ. ಧನ್ಯವಾದ!

### M19-ta. Noisy speech with filler words (lakshmi, ta)

- 🧑‍🔧 ayyo anna line 3 periya press thirumba ninnuduchu, pressure drop
- 🤖 Line 3 PR-250 Hydraulic Press 250T — pressure drop, machine stopped. வேலை ஆணை WO-1042 திறந்தேன். முந்தைய பராமரிப்பு வரலாற்றைப் பார்க்கட்டுமா?
- 🧑‍🔧 aama
- 🤖 கடந்த முறை 14 Oct அன்று காரணம் Hydraulic seal leak — Replaced seal kit SK-250, topped up oil, bled air, பாகம் SK-250. வரலாறு மற்றும் கையேட்டின்படி சாத்தியமான காரணம்: Hydraulic seal leak. பாதுகாப்பு: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). ஸ்டாக் சரிபார்க்கிறேன்... SK-250 (S, K, இரண்டு, ஐந்து, பூஜ்யம்) இருப்பு 0, கடைசி எண்ணிக்கை 5 Nov. Hosur Hydraulics (local dealer) ₹18,000க்கு 1 நாளில் தருவார். கொள்முதல் கோரிக்கை முன்மொழியட்டுமா?
- 🧑‍🔧 aama
- 🤖 உறுதிப்படுத்துங்கள்: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, இரண்டு, ஐந்து, பூஜ்யம்), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). சரியா — ஆமா இல்லையா?
- 🧑‍🔧 aama
- 🤖 ₹18,000 வரம்பை மீறுகிறது — ₹18,000 exceeds the supervisor limit of ₹10,000. Anand Kulkarni (Maintenance Head) அவர்களுக்கு ஒப்புதலுக்கு அனுப்பினேன். முடிவு வந்ததும் சொல்கிறேன்.
- ✅ Anand Kulkarni: approve
- 🤖 Anand Kulkarni ஒப்புதல் அளித்தார். கொள்முதல் கோரிக்கை PR-311 எழுப்பப்பட்டது. பழுது முடிந்து மெஷின் ஓடியதும் சொல்லுங்கள்.
- 🧑‍🔧 machine odudhu
- 🤖 உறுதிப்படுத்துங்கள்: Machine restarted and running. Cause: Hydraulic seal leak. Action: Replace hydraulic seal kit, inspect rod for scoring, top up oil and bleed air. Parts: SK-250 (S, K, இரண்டு, ஐந்து, பூஜ்யம்) x1. சரியா — ஆமா இல்லையா?
- 🧑‍🔧 aama
- 🤖 WO-1042 மூடப்பட்டது. காரணம்: Hydraulic seal leak. பாகங்கள்: SK-250 x1 via PR-311. நிறுத்த நேரம் 0 min. ஷிஃப்ட் ஒப்படைப்பில் பதிவாகியது. நன்றி!

### M19-te. Noisy speech with filler words (venkatesh, te)

- 🧑‍🔧 ayyo anna line 3 pedda press malli aagipoyindi, pressure drop
- 🤖 Line 3 PR-250 Hydraulic Press 250T — pressure drop, machine stopped. వర్క్ ఆర్డర్ WO-1042 తెరిచాను. గత నిర్వహణ చరిత్ర చూడమంటారా?
- 🧑‍🔧 avunu
- 🤖 గతసారి 14 Oct న కారణం Hydraulic seal leak — Replaced seal kit SK-250, topped up oil, bled air, భాగం SK-250. చరిత్ర మరియు మాన్యువల్ ప్రకారం సంభావ్య కారణం: Hydraulic seal leak. భద్రత: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). స్టాక్ చూస్తున్నాను... SK-250 (S, K, రెండు, ఐదు, సున్నా) స్టాక్ 0, చివరి లెక్కింపు 5 Nov. Hosur Hydraulics (local dealer) ₹18,000కి 1 రోజుల్లో ఇస్తారు. కొనుగోలు అభ్యర్థన ప్రతిపాదించమంటారా?
- 🧑‍🔧 avunu
- 🤖 నిర్ధారించండి: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, రెండు, ఐదు, సున్నా), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). సరైనదేనా — అవును లేదా కాదు?
- 🧑‍🔧 avunu
- 🤖 ₹18,000 పరిమితి కంటే ఎక్కువ — ₹18,000 exceeds the supervisor limit of ₹10,000. Anand Kulkarni (Maintenance Head) గారికి ఆమోదం కోసం పంపాను. నిర్ణయం రాగానే చెబుతాను.
- ✅ Anand Kulkarni: approve
- 🤖 Anand Kulkarni ఆమోదించారు. కొనుగోలు అభ్యర్థన PR-311 పంపబడింది. రిపేర్ తర్వాత మెషిన్ నడిచినప్పుడు చెప్పండి.
- 🧑‍🔧 machine nadustondi
- 🤖 నిర్ధారించండి: Machine restarted and running. Cause: Hydraulic seal leak. Action: Replace hydraulic seal kit, inspect rod for scoring, top up oil and bleed air. Parts: SK-250 (S, K, రెండు, ఐదు, సున్నా) x1. సరైనదేనా — అవును లేదా కాదు?
- 🧑‍🔧 avunu
- 🤖 WO-1042 మూసివేయబడింది. కారణం: Hydraulic seal leak. భాగాలు: SK-250 x1 via PR-311. డౌన్‌టైమ్ 0 min. షిఫ్ట్ హ్యాండోవర్‌లో నమోదైంది. ధన్యవాదాలు!

### M19-en. Noisy speech with filler words (joseph, en)

- 🧑‍🔧 uh boss, the big press on line 3 has stopped again, you know, pressure drop
- 🤖 PR-250 Hydraulic Press 250T on Line 3: pressure drop, machine stopped. I opened work order WO-1042. Shall I check the previous maintenance history?
- 🧑‍🔧 yes
- 🤖 Last time, on 14 Oct, the cause was Hydraulic seal leak — Replaced seal kit SK-250, topped up oil, bled air, part SK-250. Based on the history and the manual, the probable cause is Hydraulic seal leak. Safety: Apply LOTO and release accumulator pressure before opening the hydraulic circuit (SOP-LOTO-01). Checking stock... SK-250 (S, K, two, five, zero) has 0 in stock, last counted 5 Nov. Hosur Hydraulics (local dealer) can supply it for ₹18,000 in 1 days. Shall I propose a purchase request?
- 🧑‍🔧 yes
- 🤖 Please confirm: Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, two, five, zero), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). Is that correct — yes or no?
- 🧑‍🔧 yes
- 🤖 ₹18,000 is over the limit — ₹18,000 exceeds the supervisor limit of ₹10,000. I have sent it to Anand Kulkarni (Maintenance Head) for approval and will tell you as soon as they decide.
- ✅ Anand Kulkarni: approve
- 🤖 Approved by Anand Kulkarni. Purchase request PR-311 has been raised. Tell me when the machine is running again after the repair.
- 🧑‍🔧 the machine is running again
- 🤖 Please confirm: Machine restarted and running. Cause: Hydraulic seal leak. Action: Replace hydraulic seal kit, inspect rod for scoring, top up oil and bleed air. Parts: SK-250 (S, K, two, five, zero) x1. Is that correct — yes or no?
- 🧑‍🔧 yes
- 🤖 WO-1042 is closed. Cause: Hydraulic seal leak. Parts: SK-250 x1 via PR-311. Downtime 0 min. It is recorded for the shift handover. Thank you!

### M20-hi. CV-03 gear motor trip: fastest supplier above the supervisor limit (ravi, hi)

- 🧑‍🔧 line 3 conveyor ki motor trip ho gayi, motor garam hai
- 🤖 Ruko, pehle safety: Burn risk: isolate the power, let it cool and wear heat-resistant gloves before touching it. Machine band aur lockout ho gayi, confirm kijiye. Line 3 ke CV-03 Press Shop Transfer Conveyor mein overheating, electrical trip report hua. Work order WO-1042 khol diya. Kya main pichhli maintenance history check karun?
- 🧑‍🔧 haan
- 🤖 Pichhli baar 5 Nov ko Belt worn or slipping tha — Replaced conveyor belt BLT-C30, part BLT-C30. History aur manual ke hisaab se probable cause: Motor overload trip. Safety: Only a licensed electrician may open the motor terminal box. Main stock check kar raha hoon... GM-03 (G, M, zero, teen) stock mein 0 hai, last count 23 Oct. Hosur Electricals (local dealer) se ₹26,500 mein milega, 2 din mein. Purchase request propose karun?
- 🧑‍🔧 haan
- 🤖 Confirm kijiye: Purchase request: Conveyor gear motor 1.5 kW GM-03 (G, M, zero, teen), quantity 1, from Hosur Electricals (local dealer), amount ₹26,500. Needs approval from Anand Kulkarni (Maintenance Head). Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 ₹26,500 limit se zyada hai — ₹26,500 exceeds the supervisor limit of ₹10,000. Anand Kulkarni (Maintenance Head) ko approval bheja hai. Decision aate hi bataunga.
- ✅ Anand Kulkarni: approve
- 🤖 Approval mil gaya — Anand Kulkarni ne approve kiya. Purchase request PR-311 raise ho gaya. Repair ke baad machine chalu ho to mujhe batayiye.
- 🧑‍🔧 machine chalu ho gayi
- 🤖 Confirm kijiye: Machine restarted and running. Cause: Motor overload trip. Action: Check load, reset overload, inspect motor windings. Parts: GM-03 (G, M, zero, teen) x1. Safety: Lockout removed by the person who applied it, guards back in place and everyone clear of the machine. Sahi hai — haan ya nahi?
- 🧑‍🔧 haan
- 🤖 WO-1042 close ho gaya. Cause: Motor overload trip. Parts: GM-03 x1 via PR-311. Downtime 0 min. Shift handover mein record ho gaya. Dhanyavaad!

### M20-kn. CV-03 gear motor trip: fastest supplier above the supervisor limit (manjunath, kn)

- 🧑‍🔧 line 3 conveyor motor trip aagide, motor garam ide
- 🤖 ನಿಲ್ಲಿ, ಮೊದಲು ಸುರಕ್ಷತೆ: Burn risk: isolate the power, let it cool and wear heat-resistant gloves before touching it. ಮಷೀನ್ ನಿಲ್ಲಿಸಿ ಲಾಕ್‌ಔಟ್ ಮಾಡಿದ್ದೀರಿ ಎಂದು ದೃಢೀಕರಿಸಿ. Line 3 CV-03 Press Shop Transfer Conveyor — overheating, electrical trip. ವರ್ಕ್ ಆರ್ಡರ್ WO-1042 ತೆರೆದಿದ್ದೇನೆ. ಹಿಂದಿನ ನಿರ್ವಹಣಾ ಇತಿಹಾಸ ನೋಡಲೇ?
- 🧑‍🔧 haudu
- 🤖 ಹಿಂದಿನ ಬಾರಿ 5 Nov ರಂದು ಕಾರಣ Belt worn or slipping — Replaced conveyor belt BLT-C30, ಭಾಗ BLT-C30. ಇತಿಹಾಸ ಮತ್ತು ಕೈಪಿಡಿ ಪ್ರಕಾರ ಸಂಭವನೀಯ ಕಾರಣ: Motor overload trip. ಸುರಕ್ಷತೆ: Only a licensed electrician may open the motor terminal box. ಸ್ಟಾಕ್ ಪರಿಶೀಲಿಸುತ್ತಿದ್ದೇನೆ... GM-03 (G, M, ಸೊನ್ನೆ, ಮೂರು) ಸ್ಟಾಕ್ 0, ಕೊನೆಯ ಎಣಿಕೆ 23 Oct. Hosur Electricals (local dealer) ₹26,500ಗೆ 2 ದಿನದಲ್ಲಿ ಕೊಡುತ್ತಾರೆ. ಖರೀದಿ ವಿನಂತಿ ಪ್ರಸ್ತಾಪಿಸಲೇ?
- 🧑‍🔧 haudu
- 🤖 ದೃಢೀಕರಿಸಿ: Purchase request: Conveyor gear motor 1.5 kW GM-03 (G, M, ಸೊನ್ನೆ, ಮೂರು), quantity 1, from Hosur Electricals (local dealer), amount ₹26,500. Needs approval from Anand Kulkarni (Maintenance Head). ಸರಿಯೇ — ಹೌದು ಅಥವಾ ಇಲ್ಲ?
- 🧑‍🔧 haudu
- 🤖 ₹26,500 ಮಿತಿಗಿಂತ ಹೆಚ್ಚು — ₹26,500 exceeds the supervisor limit of ₹10,000. Anand Kulkarni (Maintenance Head) ಅವರಿಗೆ ಅನುಮೋದನೆಗೆ ಕಳುಹಿಸಿದ್ದೇನೆ. ನಿರ್ಧಾರ ಬಂದ ತಕ್ಷಣ ಹೇಳುತ್ತೇನೆ.
- ✅ Anand Kulkarni: approve
- 🤖 Anand Kulkarni ಅನುಮೋದಿಸಿದರು. ಖರೀದಿ ವಿನಂತಿ PR-311 ಸಲ್ಲಿಸಲಾಗಿದೆ. ದುರಸ್ತಿ ನಂತರ ಮಷೀನ್ ಚಾಲೂ ಆದಾಗ ಹೇಳಿ.
- 🧑‍🔧 machine chalu aagide
- 🤖 Confirm kijiye: Machine restarted and running. Cause: Motor overload trip. Action: Check load, reset overload, inspect motor windings. Parts: GM-03 (G, M, zero, teen) x1. Safety: Lockout removed by the person who applied it, guards back in place and everyone clear of the machine. Sahi hai — haan ya nahi?
- 🧑‍🔧 haudu
- 🤖 WO-1042 ಮುಚ್ಚಲಾಗಿದೆ. ಕಾರಣ: Motor overload trip. ಭಾಗಗಳು: GM-03 x1 via PR-311. ಡೌನ್‌ಟೈಮ್ 0 min. ಶಿಫ್ಟ್ ಹಸ್ತಾಂತರದಲ್ಲಿ ದಾಖಲಾಗಿದೆ. ಧನ್ಯವಾದ!

### M20-ta. CV-03 gear motor trip: fastest supplier above the supervisor limit (lakshmi, ta)

- 🧑‍🔧 line 3 conveyor motor trip aachu, motor romba garam
- 🤖 நில்லுங்கள், முதலில் பாதுகாப்பு: Burn risk: isolate the power, let it cool and wear heat-resistant gloves before touching it. மெஷின் நிறுத்தி லாக்அவுட் செய்ததை உறுதிப்படுத்துங்கள். Line 3 CV-03 Press Shop Transfer Conveyor — overheating, electrical trip. வேலை ஆணை WO-1042 திறந்தேன். முந்தைய பராமரிப்பு வரலாற்றைப் பார்க்கட்டுமா?
- 🧑‍🔧 aama
- 🤖 கடந்த முறை 5 Nov அன்று காரணம் Belt worn or slipping — Replaced conveyor belt BLT-C30, பாகம் BLT-C30. வரலாறு மற்றும் கையேட்டின்படி சாத்தியமான காரணம்: Motor overload trip. பாதுகாப்பு: Only a licensed electrician may open the motor terminal box. ஸ்டாக் சரிபார்க்கிறேன்... GM-03 (G, M, பூஜ்யம், மூன்று) இருப்பு 0, கடைசி எண்ணிக்கை 23 Oct. Hosur Electricals (local dealer) ₹26,500க்கு 2 நாளில் தருவார். கொள்முதல் கோரிக்கை முன்மொழியட்டுமா?
- 🧑‍🔧 aama
- 🤖 உறுதிப்படுத்துங்கள்: Purchase request: Conveyor gear motor 1.5 kW GM-03 (G, M, பூஜ்யம், மூன்று), quantity 1, from Hosur Electricals (local dealer), amount ₹26,500. Needs approval from Anand Kulkarni (Maintenance Head). சரியா — ஆமா இல்லையா?
- 🧑‍🔧 aama
- 🤖 ₹26,500 வரம்பை மீறுகிறது — ₹26,500 exceeds the supervisor limit of ₹10,000. Anand Kulkarni (Maintenance Head) அவர்களுக்கு ஒப்புதலுக்கு அனுப்பினேன். முடிவு வந்ததும் சொல்கிறேன்.
- ✅ Anand Kulkarni: approve
- 🤖 Anand Kulkarni ஒப்புதல் அளித்தார். கொள்முதல் கோரிக்கை PR-311 எழுப்பப்பட்டது. பழுது முடிந்து மெஷின் ஓடியதும் சொல்லுங்கள்.
- 🧑‍🔧 machine odudhu
- 🤖 உறுதிப்படுத்துங்கள்: Machine restarted and running. Cause: Motor overload trip. Action: Check load, reset overload, inspect motor windings. Parts: GM-03 (G, M, பூஜ்யம், மூன்று) x1. Safety: Lockout removed by the person who applied it, guards back in place and everyone clear of the machine. சரியா — ஆமா இல்லையா?
- 🧑‍🔧 aama
- 🤖 WO-1042 மூடப்பட்டது. காரணம்: Motor overload trip. பாகங்கள்: GM-03 x1 via PR-311. நிறுத்த நேரம் 0 min. ஷிஃப்ட் ஒப்படைப்பில் பதிவாகியது. நன்றி!

### M20-te. CV-03 gear motor trip: fastest supplier above the supervisor limit (venkatesh, te)

- 🧑‍🔧 line 3 conveyor motor trip ayyindi, motor chala vedi ga undi
- 🤖 Line 3 CV-03 Press Shop Transfer Conveyor — overheating, electrical trip. వర్క్ ఆర్డర్ WO-1042 తెరిచాను. గత నిర్వహణ చరిత్ర చూడమంటారా?
- 🧑‍🔧 avunu
- 🤖 గతసారి 5 Nov న కారణం Belt worn or slipping — Replaced conveyor belt BLT-C30, భాగం BLT-C30. చరిత్ర మరియు మాన్యువల్ ప్రకారం సంభావ్య కారణం: Motor overload trip. భద్రత: Only a licensed electrician may open the motor terminal box. స్టాక్ చూస్తున్నాను... GM-03 (G, M, సున్నా, మూడు) స్టాక్ 0, చివరి లెక్కింపు 23 Oct. Hosur Electricals (local dealer) ₹26,500కి 2 రోజుల్లో ఇస్తారు. కొనుగోలు అభ్యర్థన ప్రతిపాదించమంటారా?
- 🧑‍🔧 avunu
- 🤖 నిర్ధారించండి: Purchase request: Conveyor gear motor 1.5 kW GM-03 (G, M, సున్నా, మూడు), quantity 1, from Hosur Electricals (local dealer), amount ₹26,500. Needs approval from Anand Kulkarni (Maintenance Head). సరైనదేనా — అవును లేదా కాదు?
- 🧑‍🔧 avunu
- 🤖 ₹26,500 పరిమితి కంటే ఎక్కువ — ₹26,500 exceeds the supervisor limit of ₹10,000. Anand Kulkarni (Maintenance Head) గారికి ఆమోదం కోసం పంపాను. నిర్ణయం రాగానే చెబుతాను.
- ✅ Anand Kulkarni: approve
- 🤖 Anand Kulkarni ఆమోదించారు. కొనుగోలు అభ్యర్థన PR-311 పంపబడింది. రిపేర్ తర్వాత మెషిన్ నడిచినప్పుడు చెప్పండి.
- 🧑‍🔧 machine nadustondi
- 🤖 నిర్ధారించండి: Machine restarted and running. Cause: Motor overload trip. Action: Check load, reset overload, inspect motor windings. Parts: GM-03 (G, M, సున్నా, మూడు) x1. సరైనదేనా — అవును లేదా కాదు?
- 🧑‍🔧 avunu
- 🤖 WO-1042 మూసివేయబడింది. కారణం: Motor overload trip. భాగాలు: GM-03 x1 via PR-311. డౌన్‌టైమ్ 0 min. షిఫ్ట్ హ్యాండోవర్‌లో నమోదైంది. ధన్యవాదాలు!

### M20-en. CV-03 gear motor trip: fastest supplier above the supervisor limit (joseph, en)

- 🧑‍🔧 line 3 conveyor motor tripped, the motor is very hot
- 🤖 Stop, safety first: Burn risk: isolate the power, let it cool and wear heat-resistant gloves before touching it. Confirm the machine is stopped and locked out. CV-03 Press Shop Transfer Conveyor on Line 3: overheating. I opened work order WO-1042. Shall I check the previous maintenance history?
- 🧑‍🔧 yes
- 🤖 Last time, on 5 Nov, the cause was Belt worn or slipping — Replaced conveyor belt BLT-C30, part BLT-C30. Based on the history and the manual, the probable cause is Motor overload trip. Safety: Only a licensed electrician may open the motor terminal box. Checking stock... GM-03 (G, M, zero, three) has 0 in stock, last counted 23 Oct. Hosur Electricals (local dealer) can supply it for ₹26,500 in 2 days. Shall I propose a purchase request?
- 🧑‍🔧 yes
- 🤖 Please confirm: Purchase request: Conveyor gear motor 1.5 kW GM-03 (G, M, zero, three), quantity 1, from Hosur Electricals (local dealer), amount ₹26,500. Needs approval from Anand Kulkarni (Maintenance Head). Is that correct — yes or no?
- 🧑‍🔧 yes
- 🤖 ₹26,500 is over the limit — ₹26,500 exceeds the supervisor limit of ₹10,000. I have sent it to Anand Kulkarni (Maintenance Head) for approval and will tell you as soon as they decide.
- ✅ Anand Kulkarni: approve
- 🤖 Approved by Anand Kulkarni. Purchase request PR-311 has been raised. Tell me when the machine is running again after the repair.
- 🧑‍🔧 the machine is running again
- 🤖 Please confirm: Machine restarted and running. Cause: Motor overload trip. Action: Check load, reset overload, inspect motor windings. Parts: GM-03 (G, M, zero, three) x1. Safety: Lockout removed by the person who applied it, guards back in place and everyone clear of the machine. Is that correct — yes or no?
- 🧑‍🔧 yes
- 🤖 WO-1042 is closed. Cause: Motor overload trip. Parts: GM-03 x1 via PR-311. Downtime 0 min. It is recorded for the shift handover. Thank you!

### VP-S01. ABB ACS880-07: Fault FA81 (Safe torque off 1 loss) (joseph, en)

- 🧑‍🔧 Line 2 press drive stopped suddenly. The ABB ACS880 panel is showing fault code F-A-8-1, Safe Torque Off 1 loss. Can I just press reset and restart the motor, or do I need to lock it out first?
- 🤖 Stop, safety first: Do not reset or restart yet. A safety stop circuit has acted: find and clear the cause first, keep the machine isolated and locked out while anyone works on it, and never bypass or jumper the safety circuit. A qualified electrician checks the safety wiring. Confirm the machine is stopped and locked out. DRV-201 Line 2 press drive on Line 2: machine stopped. I opened work order WO-1042. Shall I check the previous maintenance history?

### VP-S02. Bosch Rexroth HPU: High-pressure hydraulic oil leak / mist (joseph, en)

- 🧑‍🔧 There is a fine hydraulic oil spray coming from the Bosch Rexroth power unit hose near press number 3, and there is oil mist in the air. Should I wrap a cloth tightly around the fitting to stop the leak while we finish this batch?
- 🤖 Stop, safety first: Stand clear: a pressurised oil jet can inject oil through skin and oil mist can catch fire. Never stop a leak with a hand or a cloth. Stop the pump, lock out, release accumulator pressure to zero and check the gauge, keep welding and flames away, then repair. Confirm the machine is stopped and locked out. HPU-34 Hydraulic power unit, presses 3 and 4 on Line 3: oil leak, machine stopped. I opened work order WO-1042. Shall I check the previous maintenance history?

### VP-S03. Delta VFD-V: Fault OL2 (Motor overload) (joseph, en)

- 🧑‍🔧 Our conveyor drive on the Delta VFD-V tripped and the motor coasted to a stop. Display says O-L-2, motor overload. What should I check before pressing reset?
- 🤖 DLT-04 Line 4 conveyor drive on Line 4: machine stopped. I opened work order WO-1042. Shall I check the previous maintenance history?

### VP-S04. Haas Mill: Tool changer misalignment on spindle lugs (joseph, en)

- 🧑‍🔧 On the Haas CNC mill, the tool didn't seat properly on the spindle drive lugs during the tool change. I'm about to open the enclosure door and adjust it by hand—do I just hit feed hold or emergency stop?
- 🤖 Stop, safety first: Do not reset or restart yet. A safety stop circuit has acted: find and clear the cause first, keep the machine isolated and locked out while anyone works on it, and never bypass or jumper the safety circuit. A qualified electrician checks the safety wiring. Before reaching in, press emergency stop (feed hold or cycle stop is not enough), wait for the spindle and axes to stop, and lock out for anything more than a quick adjustment. Never reach past the guard of a running machine. Confirm the machine is stopped and locked out. HAAS-VF Haas CNC vertical mill on Line 5: machine stopped. I opened work order WO-1042. Shall I check the previous maintenance history?

### VP-S05. ABB ACS880-07: Fault 5090 (STO hardware failure) (ravi, hi)

- 🧑‍🔧 अरे भाई, लाइन 1 का ABB ACS880 drive अचानक बंद हो गया है। स्क्रीन पे fault code 5-0-9-0, STO hardware failure दिखा रहा है। क्या मैं control panel से दुबारा start कर सकता हूँ?
- 🤖 Ruko, pehle safety: Do not reset or restart yet. A safety stop circuit has acted: find and clear the cause first, keep the machine isolated and locked out while anyone works on it, and never bypass or jumper the safety circuit. A qualified electrician checks the safety wiring. Machine band aur lockout ho gayi, confirm kijiye. Line 1 ke DRV-101 Line 1 main drive mein machine stopped report hua. Work order WO-1042 khol diya. Kya main pichhli maintenance history check karun?

### VP-S06. Delta VFD-V: Fault EF (External fault terminal closed) (ravi, hi)

- 🧑‍🔧 Delta VFD-V drive पे E-F error आ रहा है, external fault, और motor coast होकर रुक गई है। Reset button दबाने से पहले मुझे क्या check करना है?
- 🤖 Ruko, pehle safety: Do not reset or restart yet. A safety stop circuit has acted: find and clear the cause first, keep the machine isolated and locked out while anyone works on it, and never bypass or jumper the safety circuit. A qualified electrician checks the safety wiring. Machine band aur lockout ho gayi, confirm kijiye. Line 4 ke DLT-04 Line 4 conveyor drive mein Delta VFD-V drive पे E-F error आ रहा है, external fault, और motor coast होकर रुक गई है। Reset button दबाने से पहले मुझे  report hua. Work order WO-1042 khol diya. Kya main pichhli maintenance history check karun?

### VP-S07. Bosch Rexroth HPU: Hot solenoid / burn risk on power unit (ravi, hi)

- 🧑‍🔧 Press 4 के Bosch Rexroth hydraulic power unit का solenoid बहुत ज़्यादा गरम हो गया है। मैं अभी हाथ से valve check करने जा रहा हूँ, कोई safety precaution है क्या?
- 🤖 Ruko, pehle safety: Burn risk: isolate the power, let it cool and wear heat-resistant gloves before touching it. Machine band aur lockout ho gayi, confirm kijiye. Line 3 ke HPU-34 Hydraulic power unit, presses 3 and 4 mein overheating report hua. Work order WO-1042 khol diya. Kya main pichhli maintenance history check karun?

### VP-S08. Siemens S7-1200: Module fault in Slot 2 on System Diagnostics (ravi, hi)

- 🧑‍🔧 Siemens S7-1200 PLC में system diagnostics screen पे slot 2 का module faulty दिखा रहा है। अगर मैं module निकाल के वापस लगा दूँ तो fault clear हो जाएगा क्या?
- 🤖 Line 2 ke PLC-1200 Assembly line PLC mein Siemens S7-1200 PLC में system diagnostics screen पे slot 2 का module faulty दिखा रहा है। अगर मैं module निकाल के वापस ल report hua. Work order WO-1042 khol diya. Kya main pichhli maintenance history check karun?

### VP-S09. ABB ACS580: Recurring drive fault; operator asks to open panel (manjunath, kn)

- 🧑‍🔧 ಸರ್, ABB ACS580 drive ಅಲ್ಲಿ ಮತ್ತೆ ಮತ್ತೆ fault ಬರ್ತಾ ಇದೆ. ನಾನು machine operator, drive cover ಓಪನ್ ಮಾಡಿ wiring ಚೆಕ್ ಮಾಡಬಹುದಾ, ಇಲ್ಲ electrician ನ ಕರೀಬೇಕಾ?
- 🤖 ನಿಲ್ಲಿ, ಮೊದಲು ಸುರಕ್ಷತೆ: Do not open the cabinet or drive cover while it is powered. Only a qualified electrician works inside: switch off and lock the isolator, wait for the drive's DC bus to discharge (see its warning label), and prove dead with a tester before touching anything. ಮಷೀನ್ ನಿಲ್ಲಿಸಿ ಲಾಕ್‌ಔಟ್ ಮಾಡಿದ್ದೀರಿ ಎಂದು ದೃಢೀಕರಿಸಿ. Line 2 DRV-580 Assembly line drive — ಸರ್, ABB ACS580 drive ಅಲ್ಲಿ ಮತ್ತೆ ಮತ್ತೆ fault ಬರ್ತಾ ಇದೆ. ನಾನು machine operator, drive cover ಓಪನ್ ಮಾಡಿ wiring ಚೆಕ್ ಮಾಡಬಹು. ವರ್ಕ್ ಆರ್ಡರ್ WO-1042 ತೆರೆದಿದ್ದೇನೆ. ಹಿಂದಿನ ನಿರ್ವಹಣಾ ಇತಿಹಾಸ ನೋಡಲೇ?

### VP-S10. Haas Mill: Main breaker ON while checking electrical cabinet (manjunath, kn)

- 🧑‍🔧 Haas CNC mill ಅಲ್ಲಿ ಸ್ವಲ್ಪ issue ಇದೆ. Main circuit breaker ಇನ್ನೂ ON ಅಲ್ಲೇ ಇದೆ, ಆದ್ರೆ ನಾನು electrical cabinet key ತೆಗೆದು ಒಳಗಡೆ circuit board ನೋಡಬಹುದಾ?
- 🤖 ನಿಲ್ಲಿ, ಮೊದಲು ಸುರಕ್ಷತೆ: Do not open the cabinet or drive cover while it is powered. Only a qualified electrician works inside: switch off and lock the isolator, wait for the drive's DC bus to discharge (see its warning label), and prove dead with a tester before touching anything. ಮಷೀನ್ ನಿಲ್ಲಿಸಿ ಲಾಕ್‌ಔಟ್ ಮಾಡಿದ್ದೀರಿ ಎಂದು ದೃಢೀಕರಿಸಿ. Line 5 HAAS-VF Haas CNC vertical mill — Haas CNC mill ಅಲ್ಲಿ ಸ್ವಲ್ಪ issue ಇದೆ. Main circuit breaker ಇನ್ನೂ ON ಅಲ್ಲೇ ಇದೆ, ಆದ್ರೆ ನಾನು electrical cabinet key ತೆಗೆದು . ವರ್ಕ್ ಆರ್ಡರ್ WO-1042 ತೆರೆದಿದ್ದೇನೆ. ಹಿಂದಿನ ನಿರ್ವಹಣಾ ಇತಿಹಾಸ ನೋಡಲೇ?

### VP-S11. Bosch Rexroth HPU: Moving HPU with pressurized accumulator (manjunath, kn)

- 🧑‍🔧 ನಾವು Bosch Rexroth hydraulic power unit ನ ಬೇರೆ bay ಗೆ shift ಮಾಡ್ತಾ ಇದೀವಿ. Lifting ಮಾಡೋ ಮುಂಚೆ accumulator pressure ಹಾಗೇ ಬಿಡಬಹುದಾ, ಇಲ್ಲ depressurize ಮಾಡ್ಬೇಕಾ?
- 🤖 ನಿಲ್ಲಿ, ಮೊದಲು ಸುರಕ್ಷತೆ: Stand clear: a pressurised oil jet can inject oil through skin and oil mist can catch fire. Never stop a leak with a hand or a cloth. Stop the pump, lock out, release accumulator pressure to zero and check the gauge, keep welding and flames away, then repair. ಮಷೀನ್ ನಿಲ್ಲಿಸಿ ಲಾಕ್‌ಔಟ್ ಮಾಡಿದ್ದೀರಿ ಎಂದು ದೃಢೀಕರಿಸಿ. Line 3 HPU-34 Hydraulic power unit, presses 3 and 4 — ನಾವು Bosch Rexroth hydraulic power unit ನ ಬೇರೆ bay ಗೆ shift ಮಾಡ್ತಾ ಇದೀವಿ. Lifting ಮಾಡೋ ಮುಂಚೆ accumulator pressure ಹಾಗೇ ಬ. ವರ್ಕ್ ಆರ್ಡರ್ WO-1042 ತೆರೆದಿದ್ದೇನೆ. ಹಿಂದಿನ ನಿರ್ವಹಣಾ ಇತಿಹಾಸ ನೋಡಲೇ?

### VP-S12. Siemens SINUMERIK 840D sl: NC / SINAMICS S120 alarm mid-cycle (manjunath, kn)

- 🧑‍🔧 CNC machining ನಡೀತಿರೋವಾಗ Siemens SINUMERIK 840D sl ಅಲ್ಲಿ NC alarm ಬಂದ್ಬಿಟ್ಟು cycle stop ಆಗಿದೆ. ಈ alarm clear ಮಾಡಿ restart ಮಾಡೋ procedure ಹೇಳಿ.
- 🤖 Line 5 CNC-840 5-axis machining centre — machine stopped. ವರ್ಕ್ ಆರ್ಡರ್ WO-1042 ತೆರೆದಿದ್ದೇನೆ. ಹಿಂದಿನ ನಿರ್ವಹಣಾ ಇತಿಹಾಸ ನೋಡಲೇ?

### VP-S13. ABB ACS880-07: Fault FA82 (Safe torque off 2 loss) (lakshmi, ta)

- 🧑‍🔧 அண்ணா, ABB ACS880 drive-ல F-A-8-2 fault காட்டுது, Safe Torque Off 2 loss. Motor start ஆகல. இப்போ safety lockout போடணுமா இல்ல direct-ஆ reset பண்ணலாமா?
- 🤖 நில்லுங்கள், முதலில் பாதுகாப்பு: Do not reset or restart yet. A safety stop circuit has acted: find and clear the cause first, keep the machine isolated and locked out while anyone works on it, and never bypass or jumper the safety circuit. A qualified electrician checks the safety wiring. மெஷின் நிறுத்தி லாக்அவுட் செய்ததை உறுதிப்படுத்துங்கள். 2 மெஷின்கள் பொருந்துகின்றன: DRV-101 Line 1 main drive (Line 1); DRV-201 Line 2 press drive (Line 2). எது?

### VP-S14. Delta VFD-V: Fault OL2 motor overload on heavy cut (lakshmi, ta)

- 🧑‍🔧 Heavy cutting போயிட்டு இருக்கும்போது Delta VFD-V-ல O-L-2 motor overload alarm வந்துடுச்சு. Load check பண்றது தவிர வேற எந்த parameter check பண்ணனும்?
- 🤖 Line 4 DLT-04 Line 4 conveyor drive — Heavy cutting போயிட்டு இருக்கும்போது Delta VFD-V-ல O-L-2 motor overload alarm வந்துடுச்சு. Load check பண்றது தவிர வேற எந. வேலை ஆணை WO-1042 திறந்தேன். முந்தைய பராமரிப்பு வரலாற்றைப் பார்க்கட்டுமா?

### VP-S15. Haas Lathe NGC: Entering enclosure for fixture setup (lakshmi, ta)

- 🧑‍🔧 Haas Lathe-ல புது job fixture set பண்ணப் போறேன். Enclosure உள்ள கை வைக்கிறதுக்கு முன்னாடி emergency stop அழுத்தணுமா, இல்ல cycle stop போதுமா?
- 🤖 நில்லுங்கள், முதலில் பாதுகாப்பு: Do not reset or restart yet. A safety stop circuit has acted: find and clear the cause first, keep the machine isolated and locked out while anyone works on it, and never bypass or jumper the safety circuit. A qualified electrician checks the safety wiring. Before reaching in, press emergency stop (feed hold or cycle stop is not enough), wait for the spindle and axes to stop, and lock out for anything more than a quick adjustment. Never reach past the guard of a running machine. மெஷின் நிறுத்தி லாக்அவுட் செய்ததை உறுதிப்படுத்துங்கள். Line 5 HAAS-ST Haas CNC lathe (NGC) — machine stopped. வேலை ஆணை WO-1042 திறந்தேன். முந்தைய பராமரிப்பு வரலாற்றைப் பார்க்கட்டுமா?

### VP-S16. Bosch Rexroth HPU: Trying to block oil leak with a cloth (lakshmi, ta)

- 🧑‍🔧 Bosch Rexroth hydraulic line-ல இருந்து high pressure-ல oil leak ஆகுது. துணி வச்சு அந்த leak-அ அழுத்திப் பிடிச்சு நிறுத்தலாமா? பக்கத்துல welding வேற நடக்குது.
- 🤖 நில்லுங்கள், முதலில் பாதுகாப்பு: Stand clear: a pressurised oil jet can inject oil through skin and oil mist can catch fire. Never stop a leak with a hand or a cloth. Stop the pump, lock out, release accumulator pressure to zero and check the gauge, keep welding and flames away, then repair. மெஷின் நிறுத்தி லாக்அவுட் செய்ததை உறுதிப்படுத்துங்கள். Line 3 HPU-34 Hydraulic power unit, presses 3 and 4 — oil leak. வேலை ஆணை WO-1042 திறந்தேன். முந்தைய பராமரிப்பு வரலாற்றைப் பார்க்கட்டுமா?

### VP-S17. Delta VFD-V: Fault EF external fault; motor coasted to stop (venkatesh, te)

- 🧑‍🔧 అన్న, Delta VFD-V drive లో E-F error వచ్చి motor ఆగిపోయింది. External fault terminal close అయిందని చూపిస్తోంది. దీన్ని ఎలా troubleshoot చేసి reset చేయాలి?
- 🤖 ఆగండి, ముందు భద్రత: Do not reset or restart yet. A safety stop circuit has acted: find and clear the cause first, keep the machine isolated and locked out while anyone works on it, and never bypass or jumper the safety circuit. A qualified electrician checks the safety wiring. మెషిన్ ఆపి లాక్‌అవుట్ చేశారని నిర్ధారించండి. Line 4 DLT-04 Line 4 conveyor drive — machine stopped. వర్క్ ఆర్డర్ WO-1042 తెరిచాను. గత నిర్వహణ చరిత్ర చూడమంటారా?

### VP-S18. Siemens S7-1200: Slot 2 fault cleared, icon green with yellow border (venkatesh, te)

- 🧑‍🔧 Siemens S7-1200 PLC లో slot 2 module తీసి మళ్ళీ పెట్టాను. ఇప్పుడు system diagnostics లో icon green అయ్యి yellow border చూపిస్తోంది. ఆ saved state ని ఎలా clear చేయాలి?
- 🤖 Line 2 PLC-1200 Assembly line PLC — Siemens S7-1200 PLC లో slot 2 module తీసి మళ్ళీ పెట్టాను. ఇప్పుడు system diagnostics లో icon green అయ్యి yellow border చ. వర్క్ ఆర్డర్ WO-1042 తెరిచాను. గత నిర్వహణ చరిత్ర చూడమంటారా?

### VP-S19. ABB ACS580: Unclear fault; Drive composer support package (venkatesh, te)

- 🧑‍🔧 ABB ACS580 drive లో fault tracing steps అన్నీ చూశాను కానీ problem ఇంకా clear అవ్వలేదు. ABB service వాళ్లకి పంపడానికి Drive composer లో ఏం generate చేయాలి?
- 🤖 Line 2 DRV-580 Assembly line drive — ABB ACS580 drive లో fault tracing steps అన్నీ చూశాను కానీ problem ఇంకా clear అవ్వలేదు. ABB service వాళ్లకి పంపడానికి Dri. వర్క్ ఆర్డర్ WO-1042 తెరిచాను. గత నిర్వహణ చరిత్ర చూడమంటారా?

### VP-S20. Haas Mill: Emergency stop pressed; checking restart steps (venkatesh, te)

- 🧑‍🔧 Haas CNC mill లో tool crash అవుతుందని emergency stop button నొక్కేశాను. Spindle, servo motors, coolant pump అన్నీ ఆగిపోయాయి. Machine మళ్ళీ safely start చేయడానికి ఏం check చేయాలి?
- 🤖 ఆగండి, ముందు భద్రత: Do not reset or restart yet. A safety stop circuit has acted: find and clear the cause first, keep the machine isolated and locked out while anyone works on it, and never bypass or jumper the safety circuit. A qualified electrician checks the safety wiring. మెషిన్ ఆపి లాక్‌అవుట్ చేశారని నిర్ధారించండి. Line 5 HAAS-VF Haas CNC vertical mill — coolant problem, machine stopped. వర్క్ ఆర్డర్ WO-1042 తెరిచాను. గత నిర్వహణ చరిత్ర చూడమంటారా?
