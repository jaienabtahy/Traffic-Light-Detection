# NYC Walk Signal Detection

Finds pedestrian signals in photos, video or a webcam feed and reads them as **WALK** or **DON'T WALK**. The model is trained only on synthetic images.

![Detections on 12 generated test scenes](docs/examples.jpg)

*The first 12 scenes of the test set, not hand-picked. The model never saw them in training.*

## Results

Measured on 1,000 generated scenes held out from training, counting detections of at least 50% confidence:

| Signal | Precision | Recall | AP50 |
|---|---|---|---|
| WALK | 96.4% | 89.6% | 0.958 |
| DON'T WALK | 97.8% | 92.0% | 0.972 |

Size matters most. In a 320-pixel image, it finds 99% of signals at least 80 pixels tall, 94% of those from 32 to 80, and 77% of those under 32. It raised a false alarm in 4.8% of the scenes that had no lit signal. Full numbers are in [`docs/results.json`](docs/results.json).

> **Not yet tested on real walk signals.** These scores are for generated images. In a quick check on 13 ordinary photos with no signal in them, it wrongly reported WALK in 3, so expect more mistakes on real streets. Do not use this to decide when to cross.

## Try it

Needs Python 3.10 or newer.

```bash
pip install -r requirements.txt

python -m walksignal.detect photo.jpg     # saves photo_detected.jpg
python -m walksignal.detect clip.mp4      # saves clip_detected.mp4
python -m walksignal.detect 0             # webcam
```

For signals that are far away, add `--tiles 3`. It searches more close-up crops and runs slower.

## How it works

1. **Generate.** [`synth.py`](walksignal/synth.py) draws street scenes in code: day and night, crosswalks, cars, trees, people and lit windows. Signals vary in size, angle, brightness, housing and style (solid, LED dots or outline, with or without a countdown). Traffic lights, street signs and switched-off signals are added as decoys. Labels are exact because the code knows where it drew each signal.
2. **Train.** [`model.py`](walksignal/model.py) is a small TensorFlow network, about 3 MB, that predicts the center and size of each signal. It trained on 10,000 scenes on a 2-core CPU, and the best round on a separate validation set was kept.
3. **Detect.** [`detect.py`](walksignal/detect.py) runs the network on the whole frame plus overlapping close-ups, then merges the results.

## Reproduce it

```bash
python -m walksignal.train                          # 10,000 scenes, 14 rounds
python -m walksignal.evaluate                       # the table above
python -m walksignal.generate --count 1000          # export images with COCO labels
python -m pytest                                    # tests
```

## Test it on real photos

Sort photos into `real_photos/walk`, `real_photos/dont_walk` and, optionally, `real_photos/none`, then run:

```bash
python -m walksignal.evaluate --photos real_photos
```

It reports how many photos it read correctly and lists the ones it got wrong.

## History

The project began in 2022 as a Unity scene that rendered labeled images of a pedestrian signal. That scene is in [`unity/`](unity). In December 2026 the generator was rebuilt in Python, and the detector, scoring and tests were added.

## Next

- Measure accuracy on real NYC photos, then add some to training
- Smooth results across video frames
- Read the countdown number

By Jaien Abtahi
