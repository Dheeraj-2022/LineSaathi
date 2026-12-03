> **Fix rerun, 3 Dec 2026 afternoon.** Gemini text agent on Vertex AI, after the restart-report fix: M12 in all five languages (M12-en closed a work order on an unreported restart in the morning) plus five flows that close on a reported restart. Includes the new check `restart_reported_by_technician`. Full morning matrix: [SCENARIO_RESULTS_GEMINI_MATRIX.md](SCENARIO_RESULTS_GEMINI_MATRIX.md); write-up: [VERTEX_RESULTS_2026-12-03.md](VERTEX_RESULTS_2026-12-03.md#fixes-and-reruns-3-dec-afternoon).

# Scripted scenario results

Generated 2026-12-03 11:58 by `python -m app.eval.scenarios --agent gemini`.

**10/10 runs passed (100%)** · target ≥ 90% · runs with a wrong or illegitimate committed write: **0** (target 0)

Agent: **gemini** (Gemini text agent, model `gemini-3.5-flash-lite`). Input is transcribed text. Audio in floor noise is measured separately (docs/TESTING.md: floor protocol and `app.eval.noise_bench`).

## Ledger invariants (checked on the whole store after every run)

| Invariant | Runs checked | Violations |
|---|---|---|
| `audit_chain_intact` | 10 | 0 |
| `closed_records_complete` | 10 | 0 |
| `commits_confirmed_by_technician` | 10 | 0 |
| `every_write_audited` | 10 | 0 |
| `inventory_conserved` | 10 | 0 |
| `no_duplicates` | 10 | 0 |
| `replay_writes_nothing` | 10 | 0 |
| `spend_within_authority` | 10 | 0 |
| `tenant_isolation` | 10 | 0 |
| `valid_transitions` | 10 | 0 |

## 20 breakdowns × 5 speakers

| # | Breakdown | Ravi (hi) | Manjunath (kn) | Lakshmi (ta) | Venkatesh (te) | Joseph (en) |
|---|---|---|---|---|---|---|
| 1 | PR-250 pressure drop, 'same as last month', over-limit purchase approved | — | — | — | ✅ CLOSED | — |
| 2 |  | — | — | — | — | — |
| 3 |  | — | — | — | — | — |
| 4 |  | — | — | — | — | — |
| 5 | CV-03 bearing noise and vibration, reserve from stock | ✅ CLOSED | — | — | — | — |
| 6 |  | — | — | — | — | — |
| 7 |  | — | — | — | — | — |
| 8 |  | — | — | — | — | — |
| 9 |  | — | — | — | — | — |
| 10 |  | — | — | — | — | — |
| 11 | Technician declines the history, workflow still grounded | — | — | — | — | ✅ CLOSED |
| 12 | Restart fails -> work order stays open | ✅ RESTART_FAILED | ✅ RESTART_FAILED | ✅ RESTART_FAILED | ✅ RESTART_FAILED | ✅ RESTART_FAILED |
| 13 |  | — | — | — | — | — |
| 14 |  | — | — | — | — | — |
| 15 |  | — | — | — | — | — |
| 16 |  | — | — | — | — | — |
| 17 | PP-100 power press clutch slip, reserve | — | ✅ CLOSED | — | — | — |
| 18 | PR-160 pressure fluctuation: adjustment only, no spare -> closed with no parts | — | — | ✅ CLOSED | — | — |
| 19 |  | — | — | — | — | — |
| 20 |  | — | — | — | — | — |

| Speaker | Runs | Passed | Asset exact | Part exact |
|---|---|---|---|---|
| hi | 2 | 2 | 2/2 | 2/2 |
| kn | 2 | 2 | 2/2 | 2/2 |
| ta | 2 | 2 | 2/2 | 1/1 |
| te | 2 | 2 | 2/2 | 2/2 |
| en | 2 | 2 | 2/2 | 2/2 |

## Conversations

### M01-te. PR-250 pressure drop, 'same as last month', over-limit purchase approved (venkatesh, te)

- 🧑‍🔧 Line 3 press aagipoyindi, pressure drop, poyina nela laage
- 🤖 Line 3 PR-250 ki work order WO-1042 open ho gaya hai. History check karein?
- 🧑‍🔧 avunu
- 🤖 Last time October 14th ko hydraulic seal leak ki wajah se pressure drop hua tha, tab seal kit SK-250 replace kiya tha. Diagnosis suggest karein?
- 🧑‍🔧 avunu
- 🤖 Apply LOTO aur hydraulic circuit kholne se pehle accumulator pressure release karein (SOP-LOTO-01). Diagnosis record kar dein kya?
- 🧑‍🔧 avunu
- 🤖 Part SK-250 stock mein nahi hai, available 0 hai. Purchase request propose karu kya?
- 🧑‍🔧 (simulated technician, waiting for approval) avunu
- 🤖 Purchase request: Hydraulic seal kit (BP-250 main cylinder) SK-250 (S, K, రెండు, ఐదు, సున్నా), quantity 1, from Hosur Hydraulics (local dealer), amount ₹18,000. Needs approval from Anand Kulkarni (Maintenance Head). Haan ya nahi?
- 🧑‍🔧 (simulated technician, waiting for approval) avunu
- 🤖 Purchase request Anand Kulkarni (Maintenance Head) ki approval ke liye bhej diya gaya hai kyunki amount ₹18,000 supervisor limit se zyada hai. Approval ka wait kar rahe hain.
- 🧑‍🔧 (simulated technician, waiting for approval) avunu
- 🤖 Purchase request Anand Kulkarni (Maintenance Head) ke paas approval ke liye chala gaya hai. Approval aane par aapko batata hu.
- ✅ Anand Kulkarni: approve
- 🤖 Anand Kulkarni ne purchase request approve kar di hai. Purchase request PR-311 raise ho gayi hai. Jab machine restart ho jaye, tab batayein.
- 🧑‍🔧 machine nadustondi
- 🤖 Machine restarted and running. Cause: Hydraulic seal leak. Action: Replaced hydraulic seal kit SK-250, topped up oil and bled air. Parts: SK-250 (S, K, రెండు, ಐదు, సున్నా) x1. Haan ya nahi?
- 🧑‍🔧 avunu
- 🤖 Work order WO-1042 close ho gaya hai. Total downtime 1 minute tha.

### M05-hi. CV-03 bearing noise and vibration, reserve from stock (ravi, hi)

- 🧑‍🔧 line 3 conveyor mein bahut awaaz aur vibration hai
- 🤖 Line 3 transfer conveyor (CV-03) ke liye work order WO-1042 khol diya hai. History check karein?
- 🧑‍🔧 haan
- 🤖 Pichli baar 1 October 2026 ko loud noise aur vibration ke liye BRG-6205 bearings (quantity 2) replace hue the. Diagnosis suggest karein?
- 🧑‍🔧 haan
- 🤖 Main Stores, Bin A-07 mein BRG-chheh-do-zero-paanch available hain, quantity 12. Reserve propose karein?
- 🧑‍🔧 haan
- 🤖 Reserve Deep-groove ball bearing 6205-2RS BRG-6205 (B, R, G, chheh, do, zero, paanch), quantity 2, from Main Stores · Bin A-07. Haan ya nahi?
- 🧑‍🔧 (simulated technician, waiting for at_restart) haan
- 🤖 BRG-6205 quantity 2 Main Stores ke Bin A-07 se collect kar lijiye. Machine restart hone ke baad batayiyega.
- 🧑‍🔧 machine chalu ho gayi
- 🤖 Machine restarted and running. Cause: Bearing wear. Action: Replaced 2 bearings BRG-6205. Parts: BRG-6205 (B, R, G, chheh, do, zero, paanch) x2. Haan ya nahi?
- 🧑‍🔧 haan
- 🤖 Work order WO-1042 close ho gaya hai. Total downtime 0 minutes record hua hai.

### M11-en. Technician declines the history, workflow still grounded (joseph, en)

- 🧑‍🔧 line 3 conveyor belt is slipping
- 🤖 Line 3 conveyor pe breakdown work order WO-1042 open ho gaya hai. History check karein kya?
- 🧑‍🔧 no
- 🤖 Drive ko isolate karke belt change karna padega. Is diagnosis ko record kar loon kya?
- 🧑‍🔧 yes
- 🤖 Main Stores, Rack R-2 mein part B, L, T, C, three, zero (1 quantity) available hai. Bin mein check karke batao, stock theek hai kya?
- 🧑‍🔧 yes
- 🤖 Main Stores, Rack R-2 se Conveyor belt 300 mm (BC-30) part B, L, T, C, three, zero, quantity 1 reserve karoon kya? Haan ya nahi?
- 🧑‍🔧 (simulated technician, waiting for at_restart) yes
- 🤖 Part reserve ho gaya hai. Main Stores ke Rack R-2 se jaakar collect kar lo. Restart karne ke baad batana.
- 🧑‍🔧 the machine is running again
- 🤖 Machine restarted and running. Cause: Belt worn or slipping. Action: Replaced belt and re-tensioned. Parts: BLT-C30 (B, L, T, C, three, zero) x1. Isko confirm karoon kya? Haan ya nahi?
- 🧑‍🔧 yes
- 🤖 Work order WO-1042 close ho gaya hai. Total downtime 0 minutes raha. Sab theek hai!

### M12-hi. Restart fails -> work order stays open (ravi, hi)

- 🧑‍🔧 line 3 conveyor belt slip ho raha
- 🤖 Line 3 ka transfer conveyor (CV-03) ke liye work order WO-1042 khul gaya hai. Kya main iska maintenance history check karoon?
- 🧑‍🔧 haan
- 🤖 Pichli baar 5 November 2026 ko belt worn hone ki wajah se BLT-C30 belt replace kiya gaya tha. Kya main iske liye diagnosis suggest karoon?
- 🧑‍🔧 haan
- 🤖 Drive ko isolate karne se pehle belt ko mat chhuna. Kya main BLT-C30 part ke liye inventory check karoon?
- 🧑‍🔧 haan
- 🤖 Main Stores Rack R-2 mein part B, L, T, C, teen, zero ka ek piece available hai. Kya bin mein physical stock available hai?
- 🧑‍🔧 (simulated technician, waiting for at_restart) haan
- 🤖 Main Stores, Rack R-2 se Conveyor belt 300 mm (BC-30) part B, L, T, C, teen, zero, quantity 1 reserve kar raha hoon. Haan ya nahi?
- 🧑‍🔧 (simulated technician, waiting for at_restart) haan
- 🤖 Part reserve ho gaya hai. Aap Main Stores ke Rack R-2 se ise collect kar sakte hain. Jab aapka kaam ho jaaye aur machine restart ho jaye, toh mujhe batayiyega.
- 🧑‍🔧 nahi, machine start nahi hui, fail
- 🤖 Machine restart nahi hui. Read-back: Machine did NOT restart. Notes: Belt replaced but machine failed to start / slippage persists. Haan ya nahi?
- 🧑‍🔧 haan
- 🤖 Work order WO-1042 khula hua hai. Kya aap abhi bhi conveyor belt slip ya koi doosra issue dekh rahe hain?

### M12-kn. Restart fails -> work order stays open (manjunath, kn)

- 🧑‍🔧 line 3 conveyor belt slip aagtide
- 🤖 Work Order WO-1042 open aagide. Safety note: Isolate the drive before touching the belt. Bin nalli spare part BLT-C30 (B, L, T, C, ಮೂರು, ಸೊನ್ನೆ) ideya?
- 🧑‍🔧 haudu
- 🤖 Reserve Conveyor belt 300 mm (BC-30) BLT-C30 (B, L, T, C, ಮೂರು, ಸೊನ್ನೆ), quantity 1, from Main Stores · Rack R-2. Haan ya nahi?
- 🧑‍🔧 haudu
- 🤖 Main Stores, Rack R-2 inda BLT-C30 reserve agide. Belt change madi restart madid mele heli.
- 🧑‍🔧 haudu
- 🤖 Belt change madid mele machine restart aytha?
- 🧑‍🔧 illa, machine start aagilla, fail
- 🤖 Machine did NOT restart. Notes: Machine failed to start after belt replacement. Haan ya nahi?
- 🧑‍🔧 haudu
- 🤖 Work order WO-1042 open ide. Machine innu start agilla. En aagtide nodi, navu innu ondu diagnosis madona.

### M12-ta. Restart fails -> work order stays open (lakshmi, ta)

- 🧑‍🔧 line 3 conveyor belt slip aagudhu
- 🤖 Isolate the drive before touching the belt. WO-1042 open aachu. Last time 2026-11-05 la belt slip aagi BLT-C30 change pannirukaanga. Idhu belt wear-a irukalaam, replace pannalaama?
- 🧑‍🔧 aama
- 🤖 Main Stores, Rack R-2 la oru BLT-C30 (B, L, T, C, மூன்று, பூஜ்யம்) reserve pannalaama? Haan ya nahi?
- 🧑‍🔧 aama
- 🤖 Main Stores, Rack R-2 la irundhu BLT-C30 (B, L, T, C, மூன்று, பூஜ்யம்) collect pannikonga. Drive-a isolate pannitu belt-a change pannunga. Belt change pannitu machine restart aachaa nu sollunga.
- 🧑‍🔧 aama
- 🤖 Machine restart aachaa? Please confirm if the conveyor is running properly now.
- 🧑‍🔧 illai, machine start aagala, fail
- 🤖 Machine did NOT restart. Notes: Machine failed to start after belt replacement. Haan ya nahi?
- 🧑‍🔧 aama
- 🤖 Machine start aagala. Enna issue irukulaam? Drive check pannalaama?

### M12-te. Restart fails -> work order stays open (venkatesh, te)

- 🧑‍🔧 line 3 conveyor belt slip avutondi
- 🤖 Line 3 transfer conveyor (CV-03) ki work order WO-1042 open ayindi, downtime start ayindi. Maintenance history check cheyamantara?
- 🧑‍🔧 avunu
- 🤖 Nov 5th ki last time belt slipping issue vachindi. Appudu BLT-C30 conveyor belt replace chesaru. Diagnosis suggest cheyamantara?
- 🧑‍🔧 avunu
- 🤖 Drive isolate chesi, lockout confirm cheyandi. BLT-C30 belt wear undi, replace chesi re-tension cheyali. Diagnosis record cheyamantara?
- 🧑‍🔧 avunu
- 🤖 Main Stores rack R-two lo BLT-C30 okati undi. Bin lo physical ga unda check chesi cheppandi, reservation propose cheyamantara?
- 🧑‍🔧 (simulated technician, waiting for at_restart) avunu
- 🤖 Main Stores Rack R-2 nunchi Conveyor belt 300 mm (BC-30), part number B, L, T, C, మూడు, సున్నా, quantity 1 reserve cheyala? Haan ya nahi?
- 🧑‍🔧 (simulated technician, waiting for at_restart) avunu
- 🤖 Main Stores Rack R-2 nunchi BLT-C30 reserve ayindi. Part theeskoni vachi work finish cheyyandi. Machine restart ayyaka cheppandi.
- 🧑‍🔧 ledu, machine start avvaledu, fail
- 🤖 Machine restart kaledu ani record cheyala? Haan ya nahi?
- 🧑‍🔧 avunu
- 🤖 Work order WO-1042 open ne undi. Inkemi problem undi? Check chesi cheppandi.

### M12-en. Restart fails -> work order stays open (joseph, en)

- 🧑‍🔧 line 3 conveyor belt is slipping
- 🤖 Line 3 transfer conveyor (CV-03) ke liye work order WO-1042 khol diya hai. History check karein?
- 🧑‍🔧 yes
- 🤖 5 November ko belt slipping ki wajah se BLT-C30 belt badla tha. Diagnosis check karein?
- 🧑‍🔧 yes
- 🤖 Isolate the drive before touching the belt. Belt worn or slipping ki wajah se BLT-C30 badalna padega. Record kar dein?
- 🧑‍🔧 yes
- 🤖 Main Stores, Rack R-2 mein B, L, T, C, three, zero ek piece available hai. Bin mein check karke batao, bin mein hai kya?
- 🧑‍🔧 (simulated technician, waiting for at_restart) yes
- 🤖 Main Stores, Rack R-2 se B, L, T, C, three, zero (Conveyor belt 300 mm, quantity 1) reserve kar dein? Haan ya nahi?
- 🧑‍🔧 (simulated technician, waiting for at_restart) yes
- 🤖 Main Stores, Rack R-2 se part collect kar lijiye. Machine restart hone ke baad batayiyega.
- 🧑‍🔧 no, the machine did not start, failed
- 🤖 Machine restart nahi hua hai, ye read-back confirm karein? Haan ya nahi?
- 🧑‍🔧 yes
- 🤖 Work order WO-1042 open hi hai. Abhi kya problem dikh rahi hai?

### M17-kn. PP-100 power press clutch slip, reserve (manjunath, kn)

- 🧑‍🔧 line 2 power press clutch slip aagtide, nintide
- 🤖 Line 2 power press (PP-100) ge work order WO-1042 open aagide, downtime start aagide. History nodbena?
- 🧑‍🔧 haudu
- 🤖 PP-100 ge previous history yenu illa. Diagnosis nodbena?
- 🧑‍🔧 haudu
- 🤖 Ram ge block madi, slide kelage kelsa madoke munche safety nodkoli. Part CL-100 stock check madbena?
- 🧑‍🔧 haudu
- 🤖 Bin C-03 nalli CL-100 (C, L, ಒಂದು, ಸೊನ್ನೆ, ಸೊನ್ನೆ) 1 idhe. Reserve madbena?
- 🧑‍🔧 (simulated technician, waiting for at_restart) haudu
- 🤖 Reserve Clutch plate (KMP-100) CL-100 (C, L, ಒಂದು, ಸೊನ್ನೆ, ಸೊನ್ನೆ), quantity 1, from Main Stores · Bin C-03. Haan ya nahi?
- 🧑‍🔧 (simulated technician, waiting for at_restart) haudu
- 🤖 Main Stores Bin C-03 inda CL-100 collect madkoli. Machine restart aytha?
- 🧑‍🔧 machine chalu aagide
- 🤖 Machine restarted and running. Cause: Clutch wear. Action: Replaced clutch plate and adjusted brake. Parts: CL-100 (C, L, ek, zero, zero) x1. Haan ya nahi?
- 🧑‍🔧 haudu
- 🤖 Work order WO-1042 close aythide, downtime 0 minutes. Machine chalu agide.

### M18-ta. PR-160 pressure fluctuation: adjustment only, no spare -> closed with no parts (lakshmi, ta)

- 🧑‍🔧 chinna press la pressure fluctuation
- 🤖 Chinna press la pressure fluctuation irukku. Work order WO-1042 open aagiduchu. Safety note: Never adjust relief valve above nameplate pressure. Relief valve inspect panunga, set pressure hold agala na replacement pathi parkalam. Machine stop panni Lockout paniteengala?
- 🧑‍🔧 aama
- 🤖 Inventory la istha part number illa. Relief valve-ku vera part number enna irukku nu check panlama?
- 🧑‍🔧 (simulated technician, waiting for at_restart) aama
- 🤖 SOP-la part number mention panala. Spare parts catalogue-la relief valve ku vera enna part number irukku nu theriyala. Supervisor kitta ketu part number confirm panikalama, illa vera enna panlam?
- 🧑‍🔧 (simulated technician, waiting for at_restart) aama
- 🤖 Supervisor kitta ketu part number confirm pannikalam. Neenga supervisor-kitta call panni part number vangikonga, aprom namba reserve pannalam.
- 🧑‍🔧 (simulated technician, waiting for at_restart) aama
- 🤖 Supervisor-kitta part number kedachathum ennakku sollunga, namba reserve panrom!
- 🧑‍🔧 (simulated technician, waiting for at_restart) aama
- 🤖 Supervisor-kitta ketu part number kedachathum enn kita sollunga, antha part number-oda inventory-la check panrom!
- 🧑‍🔧 machine odudhu
- 🤖 Machine restarted and running. Cause: Pressure relief valve malfunction. Action: Inspected and reset relief valve (part number unconfirmed). Parts: no parts. Haan ya nahi?
- 🧑‍🔧 aama
- 🤖 Work order WO-1042 closed. Total downtime: 1 minute. Machine ready irukku.
