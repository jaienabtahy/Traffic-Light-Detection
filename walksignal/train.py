"""Train the detector on generated scenes.

    python -m walksignal.train --images 10000 --epochs 14
"""
import argparse
import os
import tempfile
from multiprocessing import Pool

import numpy as np

from . import INPUT_SIZE
from .model import build_model, encode, loss_fn
from .synth import make_scene

# Seed ranges never overlap, so no scene is shared between the splits.
TRAIN_SEED, VAL_SEED, TEST_SEED = 0, 10_000_000, 20_000_000


def _one(seed):
    img, boxes, classes, _ = make_scene(seed)
    return img, encode(boxes, classes)


def generate(first_seed, count, workers, folder):
    """Generate scenes into arrays on disk, so the dataset can be larger than RAM."""
    def array(name, shape, dtype):
        return np.lib.format.open_memmap(os.path.join(folder, f"{name}{first_seed}.npy"), "w+", dtype, (count, *shape))

    images, targets = array("x", (INPUT_SIZE, INPUT_SIZE, 3), np.uint8), None
    with Pool(workers) as pool:
        for i, (img, t) in enumerate(pool.imap(_one, range(first_seed, first_seed + count), 32)):
            if targets is None:
                targets = array("y", t.shape, np.float32)
            images[i], targets[i] = img, t
    return images, targets


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--images", type=int, default=10000)
    ap.add_argument("--val", type=int, default=600)
    ap.add_argument("--epochs", type=int, default=14)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--lr", type=float, default=2e-3)
    ap.add_argument("--out", default="models/walksignal.keras")
    a = ap.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        run(a, folder)


def run(a, folder):
    # generate before importing TensorFlow: it doesn't survive a process fork
    workers = os.cpu_count() or 1
    x, y = generate(TRAIN_SEED, a.images, workers, folder)
    vx, vy = generate(VAL_SEED, a.val, workers, folder)
    print(f"generated {len(x)} training and {len(vx)} validation scenes", flush=True)

    import tensorflow as tf
    tf.keras.utils.set_random_seed(7)

    class Batches(tf.keras.utils.PyDataset):
        def __init__(self, x, y):
            super().__init__()
            self.x, self.y = x, y
            self.rng = np.random.default_rng(7)
            self.on_epoch_end()

        def __len__(self):
            return len(self.x) // a.batch

        def on_epoch_end(self):
            self.order = self.rng.permutation(len(self.x))

        def __getitem__(self, i):
            idx = np.sort(self.order[i * a.batch:(i + 1) * a.batch])
            return self.x[idx].astype(np.float32), self.y[idx]

    model = build_model()
    steps = (len(x) // a.batch) * a.epochs
    schedule = tf.keras.optimizers.schedules.CosineDecay(1e-4, steps - steps // 20, warmup_target=a.lr,
                                                         warmup_steps=steps // 20, alpha=0.01)
    model.compile(tf.keras.optimizers.AdamW(schedule, weight_decay=1e-4), loss_fn)
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    model.fit(Batches(x, y), validation_data=Batches(vx, vy), epochs=a.epochs, verbose=2, callbacks=[
                  tf.keras.callbacks.ModelCheckpoint(a.out, save_best_only=True, monitor="val_loss")])
    # keep only what's needed to run the model
    best = build_model()
    best.set_weights(tf.keras.models.load_model(a.out, compile=False).get_weights())
    best.save(a.out)
    print("saved", a.out)


if __name__ == "__main__":
    main()
