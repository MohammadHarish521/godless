# Production tools

Run the offline validator from the repository root with `python3 tools/check_plan.py`. It checks scene counts, entry states, timings, reference names and shot text. Update both versions of the draft together.

## Working in the Higgsfield sandbox

Use a fresh output directory for each version. The supplied utilities need Python 3, NumPy, SciPy, Pillow, FFmpeg and FFprobe. The card renderer also uses P052 Roman and Nimbus Roman Regular in the URW Base 35 font directory on Linux. The scripts expect the same sandbox setup as Episode 3. They do not call a generation API.

1. Run `python3 /path/to/tools/cards.py 04 "No Clapper"` in an empty directory. This adapts the previous episode's title treatment. Preview the two JPEGs. The MP4s contain the cards and their audio. The title lasts 3.75 seconds and the closing card 2.75 seconds.
2. Prepare the selected originals with the current Higgsfield Anime Studio assembly workflow. Transcribe the actual English dialogue and check both sides of each cut. Keep one continuous window per take. Inspect the opening frames for reference artwork. Do not trim spoken words. Combine the eight scenes and both cards using the measured source durations.
3. Use the original Episode 3 base mixer as a starting point. Run `python3 /path/to/tools/mix.py cut.mp4 mix.wav 0 ...` with each actual scene and card start in seconds replacing the ellipsis. Supply zero once and omit the end time. A ten-part cut needs ten starts. The tool expects an existing stereo soundtrack. It builds quiet surf and short room-tone overlaps, applies level matching and limits peaks. It cannot repair missing dialogue or synchronize the bell for you. The scene-specific Episode 3 gain adjustments are intentionally excluded.
4. After making any necessary level and timing changes, remux with `ffmpeg -i cut.mp4 -i mix.wav -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 256k -movflags +faststart master.mp4`. Use a fresh filename.
5. Verify the final video at 1920 × 1080, 24 fps with stereo AAC at 48 kHz. Check the duration of each stream and listen across all nine transitions. Compare 100 ms on each side for abrupt level changes, and investigate any unexpected dropouts. Measure loudness with `ffmpeg -i master.mp4 -vn -af ebur128=peak=true -f null -`. Episode 3 measured −23.4 LUFS integrated, −2.4 dBTP, and no transition above 2.4 dB of change. Those numbers are references. Speech clarity and the intended pauses matter most.
