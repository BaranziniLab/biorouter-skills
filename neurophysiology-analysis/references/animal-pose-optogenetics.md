# Animal pose tracking and optogenetics notes

Written for Biorouter, in the lab's own words, as planning notes for analysing behaviour video and
light-stimulation experiments alongside recordings. They are not a protocol. Every procedure on
animals runs under the lab's approved protocol and its veterinary and safety rules: see
`animal-research-protocols` for protocol text and approvals. Nothing here sets stimulation
parameters, anaesthesia or surgery.

## Pose tracking

1. Fix the camera setup before labelling: frame rate, resolution, lens, number of views, and a
   shared clock with the recording (a TTL pulse or a frame counter written into both streams).
   Without a shared clock, behaviour cannot be aligned to spikes.
2. Choose keypoints for the question, not for completeness. Label frames that span animals,
   sessions, lighting and poses; hold out whole sessions or animals for testing, never random
   frames from the same video.
3. Report the model, its version, the training set size and the error on held-out data in pixels, and
   convert to physical units only with a calibration that was recorded.
4. Keep the tracker's per-point confidence. Mask or interpolate low-confidence points under a stated
   rule, and report how many frames that touched. Smoothing hides identity swaps; inspect trajectories
   and overlay videos on a sample before analysis.
5. Derived measures (speed, distance, body angles, bouts) are computed from the cleaned points with the
   parameters written down. Keep the raw tracks.

## Optogenetics

1. Record every stimulation event: the light source and wavelength, fibre or LED position, power
   measured at the fibre tip, pulse width, frequency and train duration, and the times as the clock
   used for recording. Log the construct, the injection and fibre placement, and the histology that
   confirmed expression and position.
2. Plan the controls in the design: animals without the opsin that receive the same light, light on
   and off epochs within animals, and a stimulation outside the target. Light itself can heat tissue
   and produce a recording artefact, and a behavioural change with light alone is not an opsin effect.
3. Recording during stimulation: expect a light-induced artefact on the electrodes. Inspect it, state
   the window excluded around each pulse and how it was handled, and do not count artefacts as spikes.
4. Identifying stimulated cells ("tagging") needs a stated criterion: short and reliable response
   latency to the light, a similar waveform with and without stimulation, and a statistical test of
   the response with its threshold written in advance. Report the number of units tested and tagged.
5. Report the stimulation parameters, the controls, the exclusions and the histology for each animal,
   including those excluded, with the reason.

## Handling data

Use animal codes, not names or cage identifiers that carry owner details, and keep protocol numbers in the
protocol folder, not in analysis files. Share tracks and stimulation logs in NWB or another documented
format with the recording (see `nwb-conversion.md`).
