# Mech Builder VR

Kotlin, Meta Spatial SDK, standalone Quest APK.

## Run it
1. Open this folder in Android Studio, let Gradle sync.
2. Quest in developer mode, plugged in, then Run.

## Controls
- Left stick: walk (relative to where you look)
- Right stick: snap turn
- Left X (bottom left face button): open the tool wheel. Point with the right controller, right trigger to pick. X again or right B closes it.
- Right A: main menu (play solo, host, find games, mech bay, pilot name).
- Left Y (top left face button): open the Mech Bay. Pick parts, paint, Workshop, Controls, Logic, save/load, then ENTER COCKPIT. In a match, Y within 9 m of your mech climbs in; Y again opens the bay panel (Controls/Logic/Exit cockpit).
- Cockpit: trigger presses buttons and switches; grip grabs levers, sliders, dials, sticks and pedals.
- Right grip: close the hand. Hand also stays closed while holding a tool.

## Files (app/src/main/java/com/mechbuilder/vr)
- `VrConfig.kt` all tunable numbers (speed, turn angle, buttons, wheel size, model orientation)
- `Inventory.kt` the tool list the wheel reads. New tool = new `.glb` in `assets/models` + one line here
- `Locomotion.kt` walking + snap turn
- `HandsAndTools.kt` gloved hands, equipped tool follows right hand
- `WheelMenu.kt` the radial menu
- `BodyInput.kt` controller reading, stick handling
- `MechVrActivity.kt` startup, panel registration, systems
- `mech/PartCatalog.kt` loads `assets/parts/parts.json` (61 parts: sockets, stats, meta). New part = new `.glb` + one entry from the Python scripts, no Kotlin change
- `mech/MechBlueprint.kt` a design (one part per slot + 3 paint colours), JSON save/load to app storage
- `mech/MechStats.kt` mass vs leg capacity, power balance, speed, armor, damage/sec, heat, validation messages
- `mech/MechAssembler.kt` builds the mech entities from a blueprint by plugging parts into sockets, recolours by material name
- `mech/MechBayPanel.kt` + `BayState.kt` the Compose bay UI (15 slots, size sliders, mirror L/R, paint, save/load)
- `mech/CustomParts.kt` + `Workshop.kt` + `WorkshopPanel.kt` the part builder: shapes (box, cylinder, sphere, cone, wedge, pyramid, ring, capsule, hex, dome, pipe), move/tilt/resize with symmetry, 8 colours, saved as JSON in app storage, stats derived from size
- `mech/MechBaySystem.kt` Y button, mech on the pad, cockpit entry/exit

## v6 changes (size, cleanup, contracts, medals, weather)
- **Size**: assets shrank from 133 MB to 61.5 MB (normal build) and 49.6 MB (`slim` build). `modeling/optimize_glb.py` indexes/dedups GLB vertices and re-encodes textures as JPEG (and resizes them above 1024 px), checking that triangle geometry is unchanged. `modeling/rebuild_assets.sh` regenerates and optimises every asset in one go. One-shot sounds are OGG (`modeling/compress_sfx.py`), loops stay WAV. Native libs and dex are stored compressed, ABI is arm64-v8a only.
- **`slim` build** (`./gradlew assembleSlim`): R8 drops unused library code. It renames nothing and optimises nothing, because the Spatial SDK looks classes up by name. It is debug-signed so it installs directly. It has not been run on a headset; if anything misbehaves, install the normal build.
- **Cleanup**: dead code and warnings removed, network line reader now bounded, bots aim at the right point on mechs, seat-transition state is reset on death/respawn/clear. Old unrunnable generator scripts moved to `modeling/legacy/`.
- **Daily contracts and medals** (`career/Contracts.kt`, `ui/CareerView.kt`): three contracts a day seeded by date, 13 medals, paid on top of match rewards. Main menu has a CAREER page.
- **Frost weather** (`fx/Weather.kt`): snowfall on Frost Rift, switchable in Settings.
- Tests: 50 now, including `ContractsTest`, `CatalogTest`, `HandGeometryTest`. Panel screenshots are in `screenshots/v6/`.

## v5 changes (mechs, map, career, settings)
- **All 65 mech parts rebuilt** by `modeling/build_mechs_v2.py` (needs numpy, scipy, scikit-image, Pillow): `mkit.py` (helpers), `mech_torso.py`, `mech_legs.py`, `mech_gear.py` (arms, heads, weapons, shoulders, backpacks, accessories). Same ids, names and stats; the script patches socket heights, hands, muzzles and flames in `parts.json` (it writes the game's old z-flipped convention). Stance is taller and heads and weapons are larger. Textures are embedded JPEGs from `texgen.py`.
- **Cockpit controls** rebuilt by `modeling/build_controls_v2.py` (same footprints and pivots). The hand tools keep their older models (`--tools` rebuilds them).
- **Career** (`career/Profile.kt`): credits and XP from every match, ranks Cadet..Legend, starter kit free, other parts priced by tier with rank gates; buy from the bay (tap BUY on a card), preview locked parts but you cannot deploy with them. Rewards are appended to the match result.
- **Frost Rift**, a second map: `modeling/build_map_frost.py` generates terrain, height grid, props, layout, sky and minimap. Pick it on the terminal. `DesertMap.DEFS` lists the maps and their lighting.
- **Settings** (`Settings.kt`, shown from the main menu): snap angle, mech turning, comfort vignette, rumble, volume. **Comfort vignette** (`ComfortSystem.kt`), **weapon recoil haptics** (`Haptics.recoil`), **paint presets / random / swap** in the bay.
- Tests: `PartsIntegrityTest` (every part has a model, sockets and muzzles), `MapDataTest`, `ProfileTest`.

## v2 changes (orientation, gloves, cockpit entry, models, UI)
- **Model facing.** The Spatial SDK keeps glTF Z (it flips X), but the code was written assuming it flipped Z, so every model faced backwards. `modeling/fix_orientation.py` wraps each GLB in a root node turned 180 degrees about Y. Run it after regenerating any asset with the old scripts (it skips files already fixed).
- **Gloves.** `modeling/build_glove.py` makes 16 poses per hand (`glove_{l,r}_i{index}_g{grip}.glb`). The index follows the trigger (pointing / resting / pulled), the other fingers follow the grip, and the curl eases between poses. Placement on the controller: `VrConfig.HAND_TILT_DEGREES`, `HAND_OFFSET_Y`, `HAND_OFFSET_Z`.
- **Cockpit entry.** `mech/SeatTransition.kt` fades out, puts your real head on the seat's eye point facing forward (standing or seated, anywhere in your play space), then fades in. Exiting fades too.
- **Cockpit and terminal.** Rebuilt with `modeling/build_cockpit_v2.py` and `modeling/build_terminal_v2.py` (hard-surface kit `modeling/hskit.py` with baked AO in vertex colours).
- **Cockpit controls.** Push buttons with your index fingertip (the cap sinks under it) and flick switches; the trigger still works when your hand is next to one. Grip to hold levers, sliders, sticks and pedals (pedals press in progressively); grip a dial and twist your wrist. A cyan ring shows what each hand can use, orange while held, and the controller clicks on press and ticks through detents (`Haptics.kt`). Hands are read after the play space moves each frame (`RigMotion`), so controls and gloves line up while the mech is driving. Lamps and gauges can now show sensors (heat, hp, ammo_l ...) as well as script variables.
- **UI.** All panels share `ui/Theme.kt` (glass panels, hover/press states). Menu, terminal, roster and bay panels render at 1000 dp per metre (`UI_DP_PER_M`); at the SDK default of 500 they were cut off. Panel screenshots without a headset: `./gradlew testDebugUnitTest --tests '*PanelShots*'` writes `app/build/outputs/roborazzi/*.png`.

## First-run tuning (not tested on a headset yet)
- Gloves sit too far forward/back or tilted on the controllers: `HAND_OFFSET_Z`, `HAND_OFFSET_Y`, `HAND_TILT_DEGREES`
- Right stick turns the wrong way: `TURN_SIGN = -1f`
- Cockpit eye point: the torso's `seat` entry in `assets/parts/parts.json` (the head is placed on it automatically)
- Bay panel doesn't react to pointing: it relies on the SDK's default controller rays, which `MechBaySystem` turns on while the panel is open

## Models (assets/models)
Hand open/grip for each side, plus hammer, welder, wrench, impact driver, paint sprayer, plasma cutter.
Grip point at the origin, handle along Y, tool tip along -Z. Emissive parts (glows) are separate meshes named `*_glow`.
`modeling/` has the scripts that generate them.
`environment.env`, `skydome.jpg` come from Meta's starter sample (MIT, see assets/LICENSE.md).

## Mech parts (assets/parts, modeling/build_mech.py)
Torsos (3), legs (4: walker, titan, tracks, spider), arms (3), heads (4), shoulders (4), backpacks (4), weapons (6).
Paint layers are the glTF materials `paint_primary`, `paint_secondary`, `paint_accent`; everything else (steel, glow) is fixed.
Parts are X-symmetric, front is -Z in the glTF, each torso lists its own `seat` point in meta.
Sockets: legs `hip` > torso `arm_l/arm_r/shoulder_l/shoulder_r/back/head` > arm `hand` > weapon.
Rebuild all: `python3 modeling/build_mech.py` (needs the production-3d-kit), then copy `out/parts/*` to `assets/parts`.

## Workshop (build your own parts)
Bay > Workshop > pick a kind > add shapes > Save. Your part then shows up (with a star) in the matching slot.
Author on the right side (+X); left slots mirror it. +Z is forward, the cyan dots on the bench are the mount points.
Mass and armour come from the volume and painted surface, so big parts are heavy. Weapons pick a fire type.
Two examples ship in `assets/starter_parts` (Gauss Lance, Radar Crown). Part files are plain JSON, see `modeling/make_examples.py`.
Primitives: `modeling/build_prims.py` writes `assets/prims/<shape>_<layer>.glb` (8 material layers each).
Add-on hardpoints (roof, left/right brow, left/right rear) take any accessory.

## Game flow (game/)
Start in the hangar with the main menu floating in front of you. Solo goes to the hangar (your mech on the garage pad, workbench to the side, terminal ahead, roster board on the wall). Walk to the terminal and press START MATCH. The desert map loads, your mech waits on your spawn pad, Y next to it climbs in.
- `GameState.kt` all menu/lobby state plus the `Command` queue the buttons post to
- `GameSystem.kt` runs the flow: commands, networking protocol, scene switching, A-button menu, terrain-following in the match
- `GamePanels.kt` main menu, terminal and roster board (Compose)
- `LobbyScene.kt` hangar, terminal and board placement (`LobbyLayout` holds the numbers)
- `DesertMap.kt` desert terrain, props, skydome, spawn pads (data from `assets/map`, built by `modeling/build_map.py`)
- `PilotAvatar.kt` the pilot: helmet, flight suit, bending arms, built from your head and hand poses
- `Net.kt` LAN play: UDP beacon on 47800 (server list), TCP on 47801 (game). The host relays everyone's poses (15 per second)
- `RemotePlayers.kt` draws other pilots and their mechs

Joining: Host on one headset, Search on the other (same Wi-Fi), JOIN. If discovery is blocked by the router, the host's IP is shown in the status line; type it into the IP box. Everyone presses READY, host presses START MATCH.
Internet play needs a relay server, which does not exist yet. LAN only.
Not built yet: damage and hit detection (shots are visual only), driving the mech (cockpit works, legs do not move you).

## Cockpit controls and MechScript
Bay > Controls: add any number of buttons, switches, levers, sliders, dials, sticks, pedals, screens (bar gauges) and lamps. Move mode lets you grab each one and place it with 1 cm snapping.
Bay > Logic: write the mech's program. Every control is a variable named after its id. Anything you assign becomes a channel.
```
on press|release|change <control> { ... }     on start { ... }
every 500ms { ... }    always { ... }    when heat_pct > 90 { ... }    after 2 { ... }
def f(a) { return a * 2 }    let x = 1    x += 1    if/else    repeat 4 { ... }
and or not && || !
```
Functions: min max abs floor ceil round sqrt sign clamp lerp sin cos tan (degrees) rand pulse(period) wave(period) str say toggle(var) approach(var, target, speed) fire(target).
Targets: LEFT RIGHT SHOULDER_L SHOULDER_R BACK ALL. Sensors: hp heat heat_cap heat_pct power mass armor players. Setting `vent` to 1 or more vents heat faster.
Workshop > Link: bind a shape of a custom part to a channel with an action (slide, swing, spin, grow, show, hide), so wings flap, hatches open, radars spin from your code.
Ten examples are in the Logic tab. Limits: 20,000 steps per frame, 1000 per repeat, depth 12, 200 timers.
Unit tests for the language: `./gradlew test` (app/src/test/.../MechScriptTest.kt).

## Models added this round
Pilot (helmet, suit, arms) in `assets/pilot`, controls in `assets/controls`, desert in `assets/map`, hangar in `assets/lobby`. Scripts: `build_pilot.py`, `build_controls.py`, `build_map.py`, `build_lobby.py`, `parts_extra.py` (25 new parts: gatling, plasma, scatter, laser, grenade, pile driver, tesla, raider and hauler torsos, strider and hover legs, claw and piston arms, cyclops, antler and bubble heads, disc/cannon/rack shoulders, wings, artillery, cargo, dish, shield generator, gun pod).

## Extra tuning
- Menu on A does nothing: `MENU_BUTTON` in `VrConfig`
- Dials turn backwards: `DIAL_TURN_SIGN`
- You float or sink on the desert: `DesertMap.groundY` is what the rig follows; check `GLTF_Z_SIGN` first, map data is flipped with it
- Pilot arms or body look rotated: constants at the top of `PilotAvatar.kt`
- Hangar panels face the wrong way: `LobbyLayout`, `LobbyScene.build`

## Combat, bots, VFX, SFX (this round)
**Damage.** Every mech has zone armour: cockpit 35 %, legs 20 %, arms 12 % each, head 10 %, backpack 11 % (of armour x `MechBody.ARMOR_TO_HP`). A shield absorbs first and recharges after 4 s. Zone at 0: a lost arm silences its weapon and shoulder pod, lost legs cut speed to 30 %, a lost backpack kills the jump jets and back weapons. Cockpit at 0 destroys the mech (explosion, 6 s respawn on the safest pad). Code: `combat/CombatWorld.kt`.

**Weapons.** `mech/Combat.kt`. Bullets, missiles, plasma, grenades and mortars fly and hit-test every frame (swept). Rail, laser, arc, flame and melee are instant rays. Missiles, mortars, grenades and plasma explode with a blast radius. Damage per shot is the part's `damage` stat times its size.

**Driving.** In the seat: left stick moves, right stick turns, right B jumps (needs jump jets). Look where you want to shoot; every barrel converges on your gaze. Fire with your cockpit triggers (default script is hold-to-fire). Speed = legs speed stat / `VrConfig.MECH_SPEED_DIVISOR` m/s.

**Bots.** Set the count (0 to 5) on the terminal or main menu. Five presets in `combat/Bots.kt`: Gnat (fast scout), Raider, Bruiser (melee), Sniper (railgun), Warlord (heavy). They keep their weapons' preferred range, strafe, aim with some error, lose parts, burn, and respawn after 9 s. Bots hit at 70 % damage. Change `BotPresets` to build your own. In online games the host runs the bots.

**Online damage.** Every shot is sent to the other players and replayed locally. Only the owner of a mech applies damage to it, and the host does it for bots. Kills and the scoreboard are decided by the host.

**Scripts** can now read `shield`, `alive`, `cockpit_pct`, `legs_pct`, `arml_pct`, `armr_pct`, `back_pct`.

**VFX** (`fx/Vfx.kt`): muzzle flashes, fireballs, rolling smoke, sparks, debris, dust, shock rings, beams, arcs, missile trails, jump-jet flame. One pool, `Vfx.MAX` particles (240).

**SFX** (`fx/Sfx.kt`, `modeling/build_sfx.py`): 40 sounds synthesized with numpy: all weapons, explosions, impacts, hit marker, damage, footsteps, jump, UI, plus loops for wind, hangar, reactor. Positional by volume and left/right pan only.

**Models.** All 61 parts and the pilot were rebuilt with the new hard-surface kit (`modeling/hs.py`, `v3_*.py`): bevelled panels, weighted normals, baked ambient occlusion, paint layers. Run `modeling/build_mech.py` to rebuild. Tools, hands, cockpit control models, the desert map and the hangar were not redone this round.

**Cost.** A full mech is about 30k triangles. Eight mechs on screen is ~240k, which is heavy for Quest. If it stutters, lower bots or tell me and I'll add low-detail versions.

## Match modes, cover, pickups (latest round)
**Modes** (pick on the terminal or main menu; host decides online):
- **Deathmatch**: every pilot and bot for themselves. First to `GameState.killLimit` (10) kills, or most kills after 8 minutes. Bots respawn.
- **Survival**: pilots team up (no friendly fire) against waves of bots. Wave n brings n+1 bots (max 7), heavier presets from wave 3, and each wave the bots get a bit sharper. 12 s break between waves and every crate comes back. 3 lives each; when everyone is out it's game over and the screen shows how far you got.
- When a match ends, everyone sees the result on the cockpit display for 12 s, then returns to the hangar.

**Bot difficulty**: Easy / Normal / Hard changes aim error, damage, turn speed and reaction time (`BotSkill` in `combat/Bots.kt`).

**Bot AI upgrades**: bots only fire when they can actually see you. Blocked by cover, they push in and flank, and if they get stuck on a wall they go round the other side. Below 40 % cockpit health they run for a repair crate. Their missiles home in on you.

**Map v2** (`modeling/build_map_v2.py`): the arena has cover now. That's container stacks, blast walls, bunkers, a fallen mech in a crater, pylons and sandstone ridges. Every prop has collision circles (`colliders` in `desert_layout.json`, loaded into `combat/Obstacles.kt`). Mechs, bots and you on foot can't pass through cover. Bullets, rails, lasers, flames and missiles stop on it, and missiles explode on it.

**Pickups** (`game/Pickups.kt`): 7 crates on pads. Repair restores 45 % of every zone, including zones that were shot off. Coolant dumps all heat and gives 10 s with no heat. Overshield adds up to 220 shield, which slowly drains. Drive over a crate to take it. It comes back after 25 s. The host decides who got it.

**Missile lock**: hold your gaze on an enemy for 0.7 s (the HUD shows "locking" then "LOCKED", with a beep). Your missiles then home on them while they stay in view. You hear a warning tone when a missile is locked on you.

**Feedback**: red edge on the HUD shows which side you were hit from. Big hits throw sparks in the cockpit. There's a low-hull alarm, streak callouts (double kill, triple, unstoppable, war machine), a pickup callout, a coolant timer, and a timer/wave/lives line on the HUD.

**Scripts** can also read `shield` above its max after an overshield pickup.

**Network messages added**: `clock`, `callout`, `over`, `pk` (crate taken/back), `h` (homing target) on `shot`, lives in `scores`, mode/skill in `lobby` and `start`.

## Look and lighting pass (latest round)
**Why things looked flat in the headset.** Spatial SDK's default shader ignores glTF vertex colours, so all the ambient occlusion that had been baked into vertex colours never showed. Every model now carries a real texture instead (`modeling/texkit.py`):
- **Mech parts, the pilot, tools, hands, cockpit controls**: a neutral detail texture (ambient occlusion, dirt in creases, worn edges, soft grime) shared by all materials of the part. glTF multiplies material colour by the texture, so paint recolouring still works.
- **Scenery** gets the same treatment, plus baked lamp light in the hangar.
- **Terrain** (`modeling/build_terrain_tex.py`): one 4096 px texture with baked sun shadows from every prop and mesa and from the dunes themselves. It also has contact darkening around props, sand ripples, wind streaks, tire lanes to the pads and a scorch mark at the wreck. The inner 200 m gets 80 % of the texels.
- **Sun direction**: the live sun (`SUN_X/Y/Z` in `GameSystem.kt`) matches the baked shadows. If you move one, move the other and re-run the bake.

**Lighting** (`GameSystem.lighting`): the hangar uses low ambient and a soft top light so the baked lamp pools read; the desert uses a hard warm sun plus a cool sky fill. The new sky (`modeling/build_sky.py`) has a sun disc, haze, clouds and three layers of distant mountains.

**Contact shadows**: Spatial SDK has no real-time shadows, so every mech, bot and pilot has a soft blob shadow (`fx/BlobShadow.kt`, `assets/fx/blob_shadow.glb`, unlit + alpha blend). It stays on the ground and shrinks while you jump.

**Rebuilt models**:
- **Hangar** (`modeling/build_hangar.py`), now 7 sections: steel deck floor, mech pad (clamps, hazard rim, light rings), service gantries (ladders, railings, service arms), walls (I-beams, corrugated panels, pipe runs, clerestory windows, bay doors, catwalk, stairs, giant doorway with a door drum), truss roof (hanging lamps, skylights, bridge crane), props (racks, crates, barrels, generator, fuel tanks, tool cart) and spare mech parts on stands. Props are solid (`LobbyScene.COLLIDERS`).
- **Outpost** (`modeling/build_outpost.py`): helipad, prefab command building, comms tower, fuel tanks.
- **Tools** (`modeling/build_tools_v2.py`): all six rebuilt hard-surface.

**Comfort**: `VrConfig.MECH_SMOOTH_TURN = false` turns the mech in snaps.

## PvP, Weapon Malyu, ammo, cockpit (latest round)
- **Bigger map.** Arena edge is now 160 m (was ~70). Four outer zones: container yard (north), trench (east), wreck field (south), bunker line (west), with lanes between. 12 far spawn pads on a 132 m ring for PvP, 8 inner pads for Survival, 13 pickups. Terrain shadows rebaked for the new layout.
- **Modes.** Deathmatch, Team Battle (RED vs BLUE, first to 25 kills), King of the Hill (hold the centre pad, 1 point/s, first to 100), Survival. Bots join every PvP mode and go for the hill in KOTH. Teammates get IFF beacons; the scoreboard shows team colours and scores.
- **Ammo types** (`combat/Ammo.kt`): Standard, AP (armour), HE (splash), Incendiary (burn over time), EMP (shield damage + heat shock), Hollow-point (unarmoured targets). Each changes damage, shield/armour multipliers, splash, speed, heat and magazine size.
- **Magazines and reload** (`combat/Weapons.kt`): every weapon has a magazine and reload time. Left stick click reloads all. HUD shows ammo per slot.
- **New weapons:** Flak Cannon (proximity burst), Arc Lance (hold to charge, release to fire), Swarm Pod (homing pellets), Mine Layer (back slot; mines arm after 1 s and last 45 s).
- **Weapon Malyu** (Bay → "Weapon Malyu" tab, `mech/WeaponForge.kt`, `mech/ForgePanel.kt`): build a weapon from frame (carbine, battle rifle, shotgun, launcher, energy, coil, lance) + barrel (short, standard, long, twin) + magazine (small, standard, drum, belt) + muzzle (brake, suppressor, choke, amp) + sight (iron, scope, smart) + ammo type. Live stats, saved to `files/weapons/*.json`, equips to either arm, and syncs to other players with your blueprint. Smart sight is needed for forged launchers to home.
- **Controls.** Triggers fire arms, grips fire shoulders (right grip also fires the back slot), A = dash (3 s cooldown, costs heat), X = flares (15 s cooldown, decoys 75 % of homing shots), left stick click = reload. Bindings are skipped while that hand is on a cockpit control. Scripts can read `trig_l trig_r grip_l grip_r btn_a btn_b btn_x stick_l stick_r` and call `fire reload dash flares`; when a script uses any controller name the defaults turn off.
- **HUD:** ammo lines, dash/flare readiness, MISSILE LOCK warning, and a radar.
- **Cockpit interior** (`assets/fx/cockpit_interior.glb`): tub, seat with harness, dashboard, side screens, overhead switch panel and a connected canopy cage, shown while seated.
- **Workshop:** undo/redo, whole-part move/scale/turn, mirror copy, snap, more fire types.
- **PvP fairness:** 3 s spawn protection, respawn at the allowed pad farthest from enemies, coolant crates refill ammo.
- Modeling: `modeling/build_v4.py` (new weapons, forge modules, cockpit), `modeling/build_map_v2.py` (bigger layout), `modeling/shots_v4.py` (screenshots).

## The big map and Weapon Malyu (latest round)
- **Map is now 1 km square** (was 400 m) with a 425 m play radius. The old arena is the **Outpost** in the middle; eight districts sit round it, linked by dirt roads: **Refinery** (storage tanks, distillation column with a burning flare stack, pipe racks, process unit), **Ghost Town** (a main street of broken two-storey houses and shops, water tower), **Salt Flats** (solar farm rows, wind turbines), **Dune Sea** (big dunes, wrecks), **Broken Bridge** (a canyon 17 m deep with a collapsed bridge), **Radar Hill** (raised plateau, radar dish, control hut), **Crash Site** (crater and a crashed dropship), **Rail Yard** (a railway across the map, station, locomotive, boxcars and tank cars). Ridged mountains close the square.
- Every new building and vehicle is modelled piece by piece (`modeling/build_map3_props.py`) and has its own baked detail texture.
- **Terrain** (`modeling/map3_plan.py`, `modeling/build_terrain3.py`): sinuous transverse dunes, roads, railway embankment, canyon, plateau, crater, mountains, all from one height function, so the walking grid, mesh, texture and prop placement agree. Nine texture tiles (4K centre, 2K ring) painted with sand, ripples, desert pavement, dry bushes, rock strata on steep ground, the canyon's cracked riverbed, salt-flat cracks, wheel ruts, ballast, town asphalt, refinery slabs and the crater burn, plus baked sun shadows of every prop and of the terrain itself.
- **Terrain blocks shots and line of sight** now (rails, lances, beams, bots' vision), not just cover props.
- **Navigation:** HUD shows the district you're in and a compass heading; radar reach is 220 m; an edge warning near the limit. **Left menu button** opens the **tactical map** (whole battlefield, you, teammates, enemies on radar, pickups, the hill).
- **Overdrive:** hold the right stick in while pushing forward to run 60 % faster; it builds heat and cuts out when you're hot. Bots far from the fight also run.
- **Spawns on the big map:** 16 pads spread across the districts plus the 8 inner Survival pads. Starts and respawns pick a pad about 150 m from the nearest enemy (never closer than 70 m) and near teammates, instead of the farthest pad (which would be half a kilometre away). Survival waves come in from about 110 m out.
- **Weapon Malyu** (renamed from Weapon Forge): the Bay tab and panel. Receivers, magazines (curved, drum with wind key, belt box with visible rounds), suppressor, and the Flak Cannon, Charge Lance, Swarm Pod and Mine Layer were remodelled with real detail: sculpted profiles, armour plates, rails, ports, bolts, grips, vents.
- Rebuild order: `build_map_v3.py` → `tex_map3.py` → `build_terrain3.py` → `build_minimap.py` → `build_v4.py weapons forge` → `finalize_assets.py`. Screens: `shots_v5.py`.

## Not verified
Nothing here has been compiled or run, and no sound has been heard (only checked numerically). Textures were checked in an offline renderer that shades like glTF (texture x material colour), not on a headset. No Kotlin compiler was available. Expect a handful of compile errors on first sync (API names, imports) and sign flips in the tuning list above.
- Kotlin in this round was written without a compiler (none available here). `ButtonThumbLClick` is assumed to exist by symmetry with `ButtonThumbRClick`.
- Grips are shared between firing shoulders and grabbing cockpit controls; firing is suppressed while a hand is on a control.
- The left menu button (tactical map) is assumed free for apps on Quest; if the system takes it, move the binding in `MechBaySystem.controllerInputs`.
- The 1 km map adds ~10 MB of terrain textures and ~330 more prop entities; frame rate on Quest 2 is untested.

## Size pass (zip 45.5 MB -> under 30 MB)
Nothing in Kotlin or the asset names changed. What changed:
- `screenshots/*.png` are now 1600 px JPEGs (docs only, not used by the app).
- Ambient `sfx/*.wav` with no energy above 10 kHz (wind, hangar, reactor, servo, explosions, death, jump, and similar) are 22.05 kHz mono instead of 44.1 kHz. Sharp sounds (guns, lasers, rail, missile) are untouched.
- GLB mesh floats are rounded to fewer mantissa bits so they deflate better: positions to ~0.3 mm or finer, normals ~0.02 degrees, UVs ~4e-6. Same format, same accessors, indices untouched.
- Embedded texture JPEGs re-encoded (q75, terrain ring tiles q70, 4:2:0, progressive). Alpha PNG (`fx/blob_shadow.glb`) untouched.
`modeling/shrink_glb.py` does the GLB part. Run it after rebuilding assets if you want the small versions again.

## QA bot (headless playtester)
`app/src/test/java/com/mechbuilder/vr/qa/` runs the REAL game logic (GameSystem, bots, combat, economy, scripts, net handlers) on the JVM under Robolectric, with the Spatial SDK's native entities faked (`FakeEcs`, `GameHarness`). `PlayBot` plays like a person and like a vandal: styles Hunter, Coward, AFK, Masher (all buttons at once), Griefer (shoots its own feet), Glitcher (tracking-loss teleports, NaN-ish poses), Menu tapper (random commands in any stage, bad map names, absurd bot counts) and Capturer. Around it: fuzzers for scripts, economy/pacing, blueprints and assembly, bundles, and hostile network messages; a bot-vs-bot duel league; and a per-weapon dummy test.

Run: `qa/run_qa.sh` (same Gradle setup as a normal build; ~25 min, one test fork, 6 GB heap). It prints findings and a 100-point scorecard (`qa/score.py`): stability 30, rules/economy 15, balance 15, pacing 10, coverage 15, performance budget 10, build 5. Latest: **100/100**. The rubric is my own and only covers what a headless bot can observe; it says nothing about how the game feels in a headset.

Bugs it found and that are fixed: entity/projectile leaks on repeated starts, flare flood, mortar shells ignoring aim distance, bot kiting forever, a Bruiser loadout that couldn't fire, an unplayable Gnat, a swarm pod that did nothing, rank pacing (Legend after 63 matches, now ~140), a 'dead' message trusting a client-supplied id, map-name path tricks, unbounded script source (stack overflow), start from the wrong stage, remote-player cap, and a slim-build keep-rules gap.
