# Biyahe (beta)

Manila jeepneys and tricycles as working public transport for Cities: Skylines II. Jeepneys run your bus lines from the ordinary bus depot. Tricycles work as taxis from the ordinary taxi depot.
*Biyahe* is Filipino for a trip, and what a driver calls a run on his route.

![A jeepney in the game](docs/game/jeepney.jpg)
![The driver's side](docs/game/jeepney-side.jpg)
![Inside: two long benches, face to face](docs/game/benches.jpg)
![A tricycle in the game](docs/game/tricycle.jpg)
![At night, outside a settlement](docs/game/night.jpg)
*In the game. The jeepneys here show another route on their signs, see [Change the route](#change-the-route). The settlement is [Eskinita](https://github.com/archondigital-modding/eskinita).*

![The five jeepneys](docs/jeepneys-front.jpg)
![Three tricycles](docs/tricycles.jpg)
![The driver's side](docs/side.jpg)
![Out the back](docs/back.jpg)

*Rendered in Blender.*

**Early test version**, made for game version 1.7.0. Seen working in the game: depots send them out, jeepneys run bus lines and pick people up at the back step, tricycles answer taxi calls, wheels roll and steer, and lights work at night. Vehicles, number plates, seated passengers and changed routes survive saving and loading.

## What it does

| | Jeepney | Tricycle |
|---|---|---|
| Runs as | a bus | a taxi |
| Comes from | the game's own bus depot | the game's own taxi depot |
| You set up | an ordinary bus line, then pick a jeepney as its vehicle | nothing but the depot |
| Seats | 18: eight on each bench, two beside the driver | 3: two in the sidecar, one behind the driver |
| Top speed | 60 km/h | 40 km/h |
| Triangles near / mid / far | about 13,000 / 5,500 / 1,350 | about 4,600 / 2,250 / 810 |

- **People you can see.** The game hides everyone who boards a bus or taxi. Here they sit inside: on the jeepney's two long benches, facing each other with their backs to the windows, and there is a driver at the wheel. They are the game's own citizens.
- **No helmets.** Not on jeepneys, and not on tricycles either.
- **Every vehicle has its own number plate**, picked at random: 40 for jeepneys, 24 for tricycles. Black on yellow, as on public vehicles in the Philippines, in the style of the 2000 series. All numbers are made up.
- **Three body colours each**, picked by the game, and a picture of each vehicle in the game's vehicle picker.

## The vehicles

| Name | Over the windscreen | Painted route |
|---|---|---|
| `BYHJeepney01` | Katas ng Saudi | Bacood, Stop & Shop |
| `BYHJeepney02` | Batang Quiapo | Punta, Quiapo (Barbosa) via Sta. Mesa |
| `BYHJeepney03` | Fast & Furious | San Andres Bukid, Herran, Leon Guinto |
| `BYHJeepney04` | Hari ng Kalsada | Cubao, Divisoria |
| `BYHJeepney05` | Fixing a Broken Heart | Parang, Cubao, Stop & Shop |
| `BYHTricycle01` | election tarpaulin for a rain cover, half the house on the roof | |
| `BYHTricycle02` | painted, with the association's number | |
| `BYHTricycle03` | stainless steel, the driver has his own windscreen | |

They follow real ones on the streets of Manila:

- The front comes from the wartime Willys jeep: a flat bonnet, round only at the sides, and a heavy bumper.
- The route is on both sides, black on yellow, and on a hand-painted board behind the glass. Some have it under the windscreen as well.
- The spare wheel stands in the driver's doorway. Always.

## Change the route

![One jeepney with another route](docs/route-changed.jpg)

Optional. With [Write Everywhere](https://mods.paradoxplaza.com/mods/92908/) by Klyte45, **rename the bus line** and every jeepney on it gets new signs:

| Name of the line | On the sides and under the windscreen | On the board behind the glass |
|---|---|---|
| never renamed | the painted route stays | the painted board stays |
| `Cubao - Quiapo` | CUBAO - QUIAPO | CUBAO |
| `Cubao - Quiapo \| Lawton` | CUBAO - QUIAPO - LAWTON | LAWTON |

What comes after the `|` goes on the board; without it, the board shows the first place. Give the line its old name back and the painted signs return.

The mod puts its two sign fonts into your city by itself, and they are saved with it. If you pick another font for Biyahe in Write Everywhere, yours stays.

## Good to know

- **Taxis are mixed.** A taxi depot sends out tricycles and ordinary taxis across the whole city, highways included.
- **A family of four in a tricycle:** three show, the fourth rides along unseen. The game lets an empty taxi take a whole family of any size.
- **The windows are dark** and not see-through, and it is dark inside at night.
- **Faster Startup** opens a city before all mods have loaded. The signs change once Write Everywhere is in.
- A save remembers the vehicles in it. Try it on a copy of your city first, and keep the mod installed for cities that use it.

## Install

**Paradox Mods (easiest):** subscribe to [Biyahe: Jeepneys and Tricycles](https://mods.paradoxplaza.com/mods/174933/Windows). One subscribe brings everything.

**By hand:** download [Biyahe 0.7.2-beta](https://github.com/archondigital-modding/biyahe/releases/tag/v0.7.2-beta), close the game and unpack the zip into `%USERPROFILE%\AppData\LocalLow\Colossal Order\Cities Skylines II\Mods\`, so that you get `Mods\Biyahe\Biyahe.dll`.

Use one or the other, not both, or everything loads twice.

### Build it yourself

1. Close the game. Build the import helper and the mod:
   ```
   dotnet build ImportHelper/BiyaheImport.csproj -c Release -p:ManagedPath="<game>/Cities2_Data/Managed"
   dotnet build Mod/Biyahe.csproj -c Release -p:ManagedPath="<game>/Cities2_Data/Managed"
   ```
2. **Models, once.** In `ImportHelper/ImportMod.cs`, set `Root` to your `Assets` folder before building. Copy `BiyaheImport.dll` to `Mods/BiyaheImport/` in the game's user folder and start the game. It opens the editor, imports everything in about five minutes and closes the game. Then take the helper out again.
3. **The mod.** Copy everything in `Mod/bin/Release/` to `Mods/Biyahe/` and start the game. `Logs/Biyahe.log` lists the vehicles as they are ready.

To put both into one folder, the way players get it: `python tools/pack.py Mod/bin/Release <user folder>/ImportedData Biyahe`. Uploading is in `tools/publish.ps1`.

Importing by hand in the asset editor is not enough: the helper also squares up the wheels and gives every lamp its job.

## Make your own

```
pip install bpy numpy pillow fonttools
python AssetKit/build_atlas.py               # the shared texture: signs, banners, paint
python AssetKit/build_kit.py Assets          # the vehicles, three detail levels each
python AssetKit/build_plates.py Assets       # the number plates
python AssetKit/build_signs.py Mod/layouts   # the changeable signs for Write Everywhere
python AssetKit/render.py out.jpg BYHJeepney01,BYHTricycle01 20
python AssetKit/render.py out.png BYHJeepney01 32 icon size=512x512   # the pictures in Mod/icons
```

| To change | Edit |
|---|---|
| Banners and painted routes | `AssetKit/build_atlas.py` |
| Boards behind the glass | `AssetKit/boards.py` |
| Seats, speed, body colours | `Mod/Fleet.cs` |
| Where people sit | `Mod/Seats.cs` |

Do not rename the vehicles: Write Everywhere and your saves find them by name.

## Security

The mod does not go online, writes no files and uses no outside packages. What it can and cannot do, and how to report a problem, is in [SECURITY.md](SECURITY.md).

## AI disclosure

I'm a developer by profession, and I made Biyahe with the same agentic AI workflow I use in my professional work. The 3D models and assets were generated with AI, using Claude and Blender. AI also helped with the scripts, code and texts. The creative direction, detailing and reviewing were done by me, through that workflow. The signs, banners and number plates are drawn by the scripts in `AssetKit/`.

## Licensing

| Part | Terms |
|---|---|
| Models and textures | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), with credit: "Biyahe by archondigital" and a link here |
| Mod code in `Mod/` and `ImportHelper/`, and the scripts in `AssetKit/` | GPL-3.0 |
| Fonts | Their own open licences, listed in [LICENSE.md](LICENSE.md) |

**About the banners.** They are phrases seen on real jeepneys and tricycles. Some are also the name of a film, a song or a singer. This is a free fan project and has nothing to do with any of them. The candidate on the tarpaulin, the operator and all number plates are made up.

Not made or endorsed by Colossal Order, Paradox Interactive or Klyte45.

It goes well with [Eskinita](https://github.com/archondigital-modding/eskinita), which builds the settlements these run past, but needs no other mod.

If you like it: [buymeacoffee.com/archondigital](https://buymeacoffee.com/archondigital).
