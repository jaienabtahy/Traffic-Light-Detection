# Original Unity scene (2022)

The first version of this project: a Unity 2020.3.25f1 scene using the Perception package (0.11.2-preview.2) to render labeled images of a pedestrian signal. The main scene is `Assets/Scenes/perception.unity`.

It is set up to render 1,000 frames, each with:

- a random background picture
- the signal rotated by up to 50° on each axis
- a random sun position (hour, day of year, latitude)
- a 2D bounding box labeled `stop_signal`

**Two things are missing on purpose.** The 91 background pictures and the Daz 3D signal model came from third parties, so they are not included. Unity will show missing references until you add your own:

1. Import a signal model, add it to the scene, and give it a Labeling component with the label `stop_signal`.
2. Import background pictures and add them to the Texture Randomizer on the `Scenario` object.

The scene has not been reopened in Unity since those files were removed. The Python generator in [`walksignal/synth.py`](../walksignal/synth.py) does the same job without Unity.
