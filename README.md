# Oath of Ash / 灰の誓い

A dark-fantasy souls-like. You wake in an open grave beneath a black sun and climb to the ruined cathedral where Valzein, the Ashen Seraph, still guards the last light.

![The start of the journey](pictures/screenshot-1.png)

## Play

1. Download **OathOfAsh-Windows.zip** from [Releases](../../releases).
2. Unzip the whole folder.
3. Open `OathOfAsh.exe`. The game is not signed, so Windows may warn you: choose **More info**, then **Run anyway**.

Windows only. Needs a graphics card with Direct3D 12 or Vulkan. If it runs slowly, lower Quality or Render scale in Settings.

| Action | Keyboard and mouse | Controller |
|---|---|---|
| Move / look | W A S D / mouse | Left / right stick |
| Roll or step back | Space | B |
| Sprint | Shift, or hold Space | Hold B |
| Attack / heavy attack | Left click / F | RB / RT |
| Guard | Right click | LB |
| Weapon skill | Q | LT |
| Parry (longsword) | C | Y |
| Lock on | Tab or middle click | Right stick click |
| Drink / interact | R / E | X / A |
| Change weapon | Mouse wheel, Z / X, or 1 2 3 | D-pad left / right |
| Pause | Esc | Start |

## Open the project

1. Get [Godot 4.8](https://godotengine.org/download/archive/) (the standard version).
2. Download this repo: **Code > Download ZIP**, then unzip it. A short path such as `C:\Games\oath-of-ash` works best.
3. In Godot choose **Import** and pick `game/project.godot`. The first import takes a few minutes.
4. Press F5 to play.

| Folder | What is in it |
|---|---|
| `game` | The Godot project: scripts, scenes, models, sound |
| `pipeline` | The Python scripts that made the models, animation, music and effects. They are here to read; they expect tools and downloads that are not included |
| `docs` | Design notes and credits |

## Credits

I made this game with AI. Every outside asset is listed in the `docs/CREDITS_*.md` files, and the licence texts are in [LICENSES.txt](LICENSES.txt).

Voices: VOICEVOX:冥鳴ひまり, VOICEVOX:麒ヶ島宗麟, VOICEVOX:青山龍星, VOICEVOX:暁記ミタマ, VOICEVOX:玄野武宏. If you reuse the voices, keep these names and follow each character's own terms.
