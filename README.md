# Street Practice: NYC Walk Signals

A prototype to help autistic kids get comfortable with everyday New York situations. They practice in a calm game first. Later, the same prompt cards could appear on AR glasses in the real world, with a grown-up beside them.

![The practice game: a New York crosswalk with a red hand, and three scenes to choose from](docs/game.png)

| Part | What it does | Status |
|---|---|---|
| [Practice game](coach) | Three scenes in the browser, one card at a time | Playable |
| [Glasses preview](walksignal/glasses.py) | The same cards over a webcam or video | Demo only |
| [Signal detector](walksignal) | Reads WALK and DON'T WALK | Tested on generated images |

> **Not ready for children to use.** It has not been reviewed by a therapist or tested with autistic people. It is not therapy, and it must never decide when someone crosses a street.

## The one rule

**No card ever tells a child to go, or that it is safe.** Cards ask ("Look left. Is a car moving?") or say to stop and wait. The grown-up decides when to cross. A detector can be wrong, and even a perfect one can't see every turning car.

In the glasses preview, that means:

- A red hand, or any doubt about the signal, shows a stop card that can't be skipped.
- A red hand during the checks starts them over.
- Once the crossing starts, the display goes blank. In NYC the red hand flashes while people are still in the crosswalk, and a stop card there could be dangerous.

[Tests](tests/test_glasses.py) enforce these rules, including the wording of every card.

## Practice game

Download the repo and open `coach/index.html` in a browser. There is nothing to install.

- **Cross the street:** stop, check the signal, look left and right, watch for turning taxis and bikes, check with a grown-up.
- **A sudden loud noise:** an elevated train, a fire truck or a dog. Work out what it is, then pick something that helps.
- **Wait in line at the bodega:** find the end of the line, wait, take a turn.

Grown-ups can change the prompt style (question, short instruction or picture only), sound, traffic, people, visual detail and speed. They can also reduce the help over time, until the child picks each next step alone. Sound is off to begin with and nothing flashes. A wrong answer just means "look again."

To add a scene, write its cards in [`coach/scenarios.js`](coach/scenarios.js) and its steps in [`coach/game.js`](coach/game.js).

## Glasses preview

![Three moments from the preview: wait, look left, check with your grown-up](docs/glasses.jpg)

```bash
pip install -r requirements.txt
python -m walksignal.glasses --demo      # makes glasses_demo.mp4, no camera needed
python -m walksignal.glasses 0           # webcam: space = next card, 1/2/3 = scene, q = quit
```

It runs on a computer. It has not been put on real glasses.

## Why practice first

Small studies suggest virtual practice can help autistic children learn street skills. In [one with six children](https://www.researchgate.net/publication/279796348_Virtual_reality_for_teaching_street-crossing_skills_to_children_with_autism), three improved on a protected real street afterward. [Another](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC7471232/) taught three children to judge whether it was safe to cross. These are very small groups, and neither tested this game or AR glasses.

## Signal detector

Finds pedestrian signals in photos, video or a webcam feed and reads them as **WALK** or **DON'T WALK**. The model is trained only on synthetic images.

![Detections on 12 generated test scenes](docs/examples.jpg)

*The first 12 scenes of the test set, not hand-picked. The model never saw them in training.*

### Results

Measured on 1,000 generated scenes held out from training, counting detections of at least 50% confidence:

| Signal | Precision | Recall | AP50 |
|---|---|---|---|
| WALK | 96.4% | 89.6% | 0.958 |
| DON'T WALK | 97.8% | 92.0% | 0.972 |

Size matters most. In a 320-pixel image, it finds 99% of signals at least 80 pixels tall, 94% of those from 32 to 80, and 77% of those under 32. It raised a false alarm in 4.8% of the scenes that had no lit signal. Full numbers are in [`docs/results.json`](docs/results.json).

> **Not yet tested on real walk signals.** These scores are for generated images. In a quick check on 13 ordinary photos with no signal in them, it wrongly reported WALK in 3, so expect more mistakes on real streets. Do not use this to decide when to cross.

### Try it

Needs Python 3.10 or newer.

```bash
pip install -r requirements.txt

python -m walksignal.detect photo.jpg     # saves photo_detected.jpg
python -m walksignal.detect clip.mp4      # saves clip_detected.mp4
python -m walksignal.detect 0             # webcam
```

For signals that are far away, add `--tiles 3`. It searches more close-up crops and runs slower.

### How it works

1. **Generate.** [`synth.py`](walksignal/synth.py) draws street scenes in code: day and night, crosswalks, cars, trees, people and lit windows. Signals vary in size, angle, brightness, housing and style (solid, LED dots or outline, with or without a countdown). Traffic lights, street signs and switched-off signals are added as decoys. Labels are exact because the code knows where it drew each signal.
2. **Train.** [`model.py`](walksignal/model.py) is a small TensorFlow network, about 3 MB, that predicts the center and size of each signal. It trained on 10,000 scenes on a 2-core CPU, and the best round on a separate validation set was kept.
3. **Detect.** [`detect.py`](walksignal/detect.py) runs the network on the whole frame plus overlapping close-ups, then merges the results.

### Reproduce it

```bash
python -m walksignal.train                          # 10,000 scenes, 14 rounds
python -m walksignal.evaluate                       # the table above
python -m walksignal.generate --count 1000          # export images with COCO labels
python -m pytest                                    # tests
```

### Test it on real photos

Sort photos into `real_photos/walk`, `real_photos/dont_walk` and, optionally, `real_photos/none`, then run:

```bash
python -m walksignal.evaluate --photos real_photos
```

It reports how many photos it read correctly and lists the ones it got wrong.

## History

The idea from the start was to help autistic kids practice in a virtual place, then carry the same prompts into the real one. The first step, in 2022, was a Unity scene that rendered labeled images of a pedestrian signal. That scene is in [`unity/`](unity). In December 2026 the generator was rebuilt in Python, and the detector, practice game, glasses preview and tests were added.

## Next

- Get the cards and steps reviewed by an occupational or behavior therapist, autistic people and parents
- Measure accuracy on real NYC photos, then add some to training
- Smooth results across video frames
- Read the countdown number

By Jaien Abtahi
