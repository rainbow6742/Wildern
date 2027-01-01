# Moving the old game's features over

Everything the side-view game in `wildern/` can do, and what happens to it in the new game.
Each step leaves the game playable, so each can be released on its own. Numbers are the old
game's, as a starting point.

**Converting numbers:** old tiles are 32 pixels, new ones 16. Halve distances and speeds in
pixels. Times, health and damage stay the same.

Already in the new game: generated world, mining, placing, hotbar, day and night, torches,
a cave, walking and tool animations, fullscreen.

## To decide

The suggestion applies unless decided otherwise.

| # | Question | Suggestion |
| --- | --- | --- |
| 1 | Where do diamond and deepslate go? | In the deeper caves, from the second down, with lava |
| 2 | Leaves are needed for beds, but trees are now one piece | A felled tree gives 3 wood and 1-2 leaves, and sometimes an apple |
| 3 | Hunger ran out in 83 seconds on Normal | Much slower: about one full day (8 minutes) |
| 4 | Slime, rotten flesh, fish, squid and larom had no use | Fish and squid become food; decide the rest with mobs |
| 5 | Is water still a wall, or can you swim? | Decided: you can swim, and drown |
| 6 | Can old saves be opened? | No: old worlds are side views |

## 1. Crafting and tools

- [ ] All items, with icons (dirt and sand are in): snow, ice, leaf, deepslate, diamond, stick,
      workbench, bed, apple, 3 pickaxes, 4 armors, mob drops (`wildern/blocks.py`)
- [ ] Inventory screen on I, with names and descriptions
- [ ] Hotbar of 9 slots that the player fills, instead of one fixed slot per item
- [ ] Hand crafting: planks, sticks, workbench
- [ ] Workbench: the other 9 recipes, within 3 tiles of a placed one
- [ ] Pickaxe tiers: wood for stone and deepslate; stone for coal, copper and iron; iron for
      diamond. Without the right one a block still breaks but gives nothing, and says why
- [ ] Better pickaxes mine faster: 16% per tier
- [ ] Old mining times (`mining_time` in `wildern/game/mining.py`); the prototype's are shorter
- [ ] Remove `STARTER_ITEMS`

Done when: from empty hands, a player can get to an iron pickaxe.

## 2. Saving

- [ ] Save all levels, player, inventory, time and seed to the user's folder, with a version number
- [ ] Store whole maps, not just the changes, so a new generator cannot break old saves
- [ ] Save every 30 seconds, on F5 and when closing the window
- [ ] Load on start; a broken file must give a message, not a crash, and never be overwritten
- [ ] Tests: a saved game loads back the same, and a save from every older version still opens

Done when: closing and reopening continues where you were. From here on, changes to items or
maps must keep old saves working.

## 3. Health and food

- [x] Health of 100 with a bar; heals 1 per second
- [x] Falls of more than 3 blocks hurt, 25 health per block (new)
- [ ] Hunger (decision 3); at zero it costs 4 health per second
- [x] Growing lettuce and tomatoes, which heal on R (new)
- [ ] Apples on R: +30 hunger, and 3 extra health per second for 100 seconds
- [ ] Armor: takes off 10, 20, 35 or 50% of damage; worn armor shows on the character
- [x] Death: back at the spawn point with 60 health, without items
- [ ] Keep Inventory: a choice to not lose items
- [ ] Bed: sets the spawn point; at night it also skips to sunrise
- [x] Hurt animation: flashes red

## 4. Mobs and combat

- [x] Attack with F or a click: 1 damage, every 0.35 seconds
- [x] Health bars on hurt mobs, and knockback (new)
- [ ] Loot
- [x] Walking around obstacles; the old mobs only jumped over them

| | Mob | Health | Damage | Where and when | Drops |
| --- | --- | --- | --- | --- | --- |
| [x] | Slime | 3-4 | 8 | By day too; 7 at the start, 12 on Hard | Slime |
| [x] | Zombie | 4-5 | 10 | At night, up to 8, a new one every 7 s; gone by day | Rotten flesh |
| [x] | Skeleton (new) | 4 | 8 | At night, up to 4, every 10 s; shoots arrows | Nothing |
| [ ] | Cave spider | 5 | 10 | In the cave, up to 5, every 12 s | Nothing |
| [ ] | Fish | 2 | 0 | Water, up to 5, every 12 s | Fish |
| [ ] | Squid | 2 | 0 | Water, up to 3, every 12 s | Squid |
| [ ] | Larom | 5 | 10 | Lava, up to 3, every 10 s | Larom |

Mobs hit about once a second while touching the player. The larom waits for lava in step 5.

## 5. World

- [ ] Snow area with snow, ice and snowy trees; ice is slippery
- [x] Digging down through every spot, into caves without end, seen from straight above
- [ ] Deeper caves with deepslate, diamond and lava (decision 1); lava costs 15 health
      per second and glows
- [ ] Digging up snow, once there is a snow area
- [ ] Regrowing trees (new): the island is finite, so wood could run out

## 6. Weather and music

- [ ] New weather every day: 13 in 16 clear, 2 in 16 rain, 1 in 16 thunderstorm
- [ ] Rain, snow in the snow area, darker storms; none of it in the cave
- [ ] Lightning every 3-8 seconds in a storm: 30 damage within 1 tile
- [ ] Move the 9 songs from `assets/` to `topdown/assets/music/`
- [ ] Choose the song: cave, then snow area, then rain or storm, then day or night
      (`plains_music_mix` in `wildern/game/music.py`), fading between songs
- [ ] Sound effects (new): steps, mining, hits

## 7. Menus and settings

- [x] Title screen over a drifting island: Play, Fullscreen, Quit
- [ ] Title screen buttons for creating and loading worlds and for settings, once those exist
- [ ] Pause menu (Escape), which really pauses the game, with a way back to the title screen
- [ ] Create a world: name, seed, Peaceful/Normal/Hard, hunger, Keep Inventory
- [ ] Peaceful has no hostile mobs; difficulty also sets hunger speed and number of slimes
- [ ] List of worlds: play, edit, delete after asking
- [ ] Characters: Ranger, Explorer and Gardener, with their own colors and speeds
- [ ] Settings: volume (new), zoom, fullscreen; remembered between runs

## 8. Remove the side-view game

Only when the user asks for it, and with every step above done or dropped.

- [ ] Go through `wildern/` once more for anything missing here
- [ ] Delete `wildern/`, `assets/` and its tests (all but `tests/test_topdown.py`)
- [ ] Remove the parts about it in `README.md`, `AGENTS.md` and `.gitignore`

## Not moving over

These only make sense in a side view, or are replaced by something else:

- Looking left and right (Q/E), cave and dirt background walls
- Flowing water and lava, falling sand, decaying leaves
- The endless world: the island has an edge
- Drifting clouds; cloud shadows on the ground could take their place

## Alongside

- [ ] Replace the placeholder art, one sheet at a time
