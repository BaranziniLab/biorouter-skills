# Voice acoustics

Written for Biorouter. The idea of summarising speech recordings as pitch, perturbation and
clarity features comes from the prosody extraction method of the wispr-analytics skill (glebis
claude-skills, MIT; method only, no text or code taken; see `LICENSE-UPSTREAM`). The Wispr
database, dictionary, live capture and mood prompts of that project are not part of this route.
Audio sits in the person's own folder and is read in place.

This route measures acoustic properties of speech for research. It does not diagnose, screen,
or infer mood, disease or identity from a voice, and no number here is a clinical result.

## Install the analysis library yourself

The route uses Praat through `praat-parselmouth`. That package is licensed GPL-3.0-or-later. It is
not bundled with this skill: the person installs it into a project environment, pinned and with
hashes, for example `pip install --require-hashes -r requirements.txt` with the version and hashes the
person approved. Keep the environment local to the project and state the version in the record. If a
GPL dependency is not acceptable for the project, stop here and use a different route.

## Privacy rules

- Raw audio is a voice recording of a person, a biometric and often health data. Work on it only in
  a private-model chat, and read the files where they are: do not copy them to temporary folders and
  refuse paths outside the folder the person named.
- Never send study audio to a cloud speech-to-text service to get word counts. Word counts and
  speech duration come from a transcript the person supplies or a local transcriber they approve (see
  `audio-transcription`).
- A feature table is not automatically safe. A per-session or per-participant table with recording
  dates is health data under the HIPAA Safe Harbor list, because dates finer than the year identify.
  Before a table leaves a private chat: coded participant ids only, dates as year or as days from a
  study anchor, no transcripts or utterance text, no file names that carry names or record numbers,
  and a pass of `phi-deidentification`. `scripts/feature_table_check.py` flags the obvious problems in a
  CSV (named identifier, date, path and free-text columns, compact dates and epoch times, file names in
  any column, and ids that do not look like study codes); it does not prove a table is clean. It cannot
  see a short name used as a code, a date written in words it does not list, or short free text.
- Tables of features can still re-identify small groups. Report group-level summaries with the group
  size, and say so when a group is small.

## Features

| Feature | What it is | Notes |
| --- | --- | --- |
| F0 (pitch) | Fundamental frequency of voiced frames | Set the pitch floor and ceiling for the speaker group (for example about 75 to 500 Hz for adult speech) and state them |
| F0 variability | SD of voiced F0, and the coefficient of variation | A descriptive spread, not "expressiveness" or mood |
| Jitter (local) | Cycle-to-cycle variation in period | Fragile on short or noisy clips |
| Shimmer (local) | Cycle-to-cycle variation in amplitude | Same caveat |
| HNR | Harmonics-to-noise ratio in dB | Sensitive to room noise and the microphone |
| Intensity | Loudness contour in dB | Depends on gain and distance; compare only within one setup |
| Speech rate and pause share | Words per minute of speech time, share of the clip not speaking | Needs a transcript or a speech-activity segmentation; say which |

## Procedure

1. Record the confounds first: device, microphone, codec, sampling rate, gain settings, room, task
   (sustained vowel, reading, free speech). Features compare only within one setup.
2. Check the files: sampling rate at least 16 kHz, mono or a stated channel, no clipping, enough voiced
   frames. Clips with too few voiced frames are listed as failed, not silently dropped.
3. Compute the features with explicit settings (pitch floor and ceiling, window length, the
   period floor and ceiling and maximum period factor used for perturbation). Each fragile feature
   that fails on a clip is recorded as missing for that clip, not zero.
4. Aggregate with the unit of analysis stated. Weight by voiced time when a mean of clips would give a
   one-second clip the weight of a one-minute clip.
5. Report counts: clips read, clips analysed, clips failed per feature.

A short sketch with the Praat bindings, to adapt (run it only in the person's installed environment):

```python
import parselmouth
from parselmouth.praat import call

FLOOR_HZ, CEILING_HZ = 75, 500              # state these for the speaker group
SHORTEST_S, LONGEST_S, MAX_PERIOD_RATIO, MAX_AMP_RATIO = 0.0001, 0.02, 1.3, 1.6

sound = parselmouth.Sound("/absolute/path/clip.wav")   # read in place
track = sound.to_pitch(pitch_floor=FLOOR_HZ, pitch_ceiling=CEILING_HZ)
hz = track.selected_array["frequency"]
voiced_hz = hz[hz > 0]                       # zero marks an unvoiced frame
cycles = call(sound, "To PointProcess (periodic, cc)", FLOOR_HZ, CEILING_HZ)
period_jitter = call(cycles, "Get jitter (local)", 0, 0, SHORTEST_S, LONGEST_S, MAX_PERIOD_RATIO)
amp_shimmer = call([sound, cycles], "Get shimmer (local)", 0, 0,
                   SHORTEST_S, LONGEST_S, MAX_PERIOD_RATIO, MAX_AMP_RATIO)
clarity_db = call(sound.to_harmonicity_cc(), "Get mean", 0, 0)
```

Treat an undefined value from Praat as missing, and treat a very negative HNR as undefined.

## Interpreting

Differences between speakers, microphones and tasks are usually larger than within-person change over
time. Do not describe an individual's voice as "stressed", "depressed" or "tired" from these numbers.
A group-level association needs a design, a comparison and uncertainty like any other measurement:
see `statistical-modeling-bayes`.
