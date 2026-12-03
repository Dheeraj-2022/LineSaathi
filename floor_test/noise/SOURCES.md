# Stand-in floor noise for `app.eval.noise_bench`

These are library recordings of factories, presses and forges. Use them as `--noise` until we have a 2–5 minute recording of
our own press shop (docs/TESTING.md, floor protocol step 1). A report that uses one of these files should say it is library
audio, not a recording from our floor.

The audio is **not in git** (see `.gitignore`); only this file is. To rebuild it, download each source below into `raw/` or
`raw_bbc/`, then run this from `floor_test/noise/`:

```bash
mkdir -p 16k
for f in raw/*.flac raw_bbc/*.wav; do
  ffmpeg -nostdin -y -i "$f" -ac 1 -ar 16000 -sample_fmt s16 "16k/$(basename "${f%.*}").wav"
done
```

`16k/` holds 16 kHz, 16-bit, mono PCM WAV (the bench's native rate). Downloaded on 2026-12-02. Total: about 38 minutes.

## Public domain: free to use and redistribute

| File (`16k/`) | Length | Source |
|---|---|---|
| `hgr_warehouse.wav` | 10:40 | [HGR Industrial Surplus, Euclid OH, Warehouse](https://archive.org/details/aporee_72901_85112) (Public Domain Mark 1.0) |
| `sse_banging_around_in_huge_building_interior.wav` | 2:05 | [SSE Library: AMBIENCE](https://archive.org/details/SSE_Library_AMBIENCE), `INDUSTRIAL/` (CC0 1.0) |
| `sse_busy_factory_floor_many_voices.wav` | 0:16 | same |
| `sse_factory_interior_with_large_exhaust_fan.wav` | 0:20 | same |
| `sse_general_movement_on_factory_or_repair_shop.wav` | 0:41 | same |
| `sse_general_movement_on_factory_with_metal_hits.wav` | 0:56 | same |
| `sse_industrial_interior_short_but_can_be_looped.wav` | 0:05 | same |
| `sse_large_industrial_factory_much_hammering.wav` | 0:12 | same |

## BBC Sound Effects: personal, educational and research use only (RemArc licence)

You **may not redistribute** these files or use them commercially. Keep them out of the repo, demos and the submission video.
Use them only for internal benchmark runs. Download: `https://sound-effects-media.bbcrewind.co.uk/wav/<id>.wav`.

| File (`16k/`) | Length | BBC id | Description |
|---|---|---|---|
| `bbc_coining_press_drop_forge_speech.wav` | 1:18 | 07049052 | Coining press in operation in drop forge shop, some indistinct speech |
| `bbc_hydraulic_press_weingarten.wav` | 3:08 | 07074061 | Weingarten hydraulic press operating |
| `bbc_giant_press.wav` | 1:01 | 07054005 | Giant press |
| `bbc_drop_forge_interior.wav` | 2:30 | 07049051 | Drop forge shop, interior, atmosphere |
| `bbc_loewy_forge_close.wav` | 1:55 | 07034236 | Loewy forge, close perspective |
| `bbc_swift_planer_machine_section.wav` | 2:00 | 07034237 | Swift planer operating with machine section atmosphere |
| `bbc_factory_atmosphere_arc_furnace.wav` | 4:02 | 07034234 | Factory atmosphere & arc furnace |
| `bbc_arc_furnace_control_platform.wav` | 2:40 | 07034233 | Hereaus Arc Furnace control platform, general machinery background |
| `bbc_motor_industry_air_saw.wav` | 1:12 | 07024059 | Factories: Motor Industry, Air saw |
| `bbc_motor_industry_air_chisel.wav` | 1:17 | 07024058 | Factories: Motor Industry, Air chisel |

## Not downloaded

- **Freesound.org** (KMerrell printing press, aerror CNC cooler, Sclolex and RutgerMuller packs): these need a logged-in
  Freesound account. Licences vary by clip (Sampling+, CC-BY), so record attribution here if you add any.
- **"Sound Effects Volume 3"** (archive.org, 1962 Major Records LP): there is no licence on the item, so treat it as copyrighted.

## Suggested use

```bash
cd backend
# press shop (closest to an Indian stamping line; internal runs only)
python -m app.eval.noise_bench --clips ../floor_test/ravi --noise ../floor_test/noise/16k/bbc_hydraulic_press_weingarten.wav --dry-run
# redistributable, for anything shown publicly
python -m app.eval.noise_bench --clips ../floor_test/ravi --noise ../floor_test/noise/16k/hgr_warehouse.wav --snr clean,20,10,5,0
```
