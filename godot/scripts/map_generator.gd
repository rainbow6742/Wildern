class_name MapGenerator
## Makes the maps. The same seed always gives the same maps.

const ISLAND_SIZE := Vector2i(96, 96)
const CAVE_SIZE := Vector2i(56, 44)


static func island(world_seed: int) -> MapData:
	var map := MapData.new(ISLAND_SIZE)
	var rng := RandomNumberGenerator.new()
	rng.seed = world_seed
	var height := _noise(world_seed, 0.045)
	var forest := _noise(world_seed + 1, 0.09)
	var rocks := _noise(world_seed + 2, 0.13)
	var center := ISLAND_SIZE / 2
	map.spawn = center
	for y in map.size.y:
		for x in map.size.x:
			var cell := Vector2i(x, y)
			# Sinks into the sea towards the edges, and is always dry land in the middle.
			var away := Vector2(cell - center).length() / (ISLAND_SIZE.x * 0.5)
			var level := height.get_noise_2d(x, y) + 0.42 - pow(away, 3.0) * 1.1
			if away < 0.12:
				level = 1.0
			map.ground[cell] = "water" if level < 0.0 else "sand" if level < 0.09 else "grass"
			if map.ground[cell] != "grass" or away < 0.08:
				continue
			if rocks.get_noise_2d(x, y) > 0.34:
				map.objects[cell] = "stone"
			elif rng.randf() < 0.03 + maxf(0.0, forest.get_noise_2d(x, y)) * 0.55:
				map.objects[cell] = "tree" if rng.randf() < 0.6 else "tree_light"
			elif rng.randf() < 0.12:
				map.decor[cell] = rng.randi_range(0, 3)
	_put_cave_mouth(map)
	return map


static func cave(world_seed: int) -> MapData:
	var map := MapData.new(CAVE_SIZE)
	map.has_sky = false
	var rng := RandomNumberGenerator.new()
	rng.seed = world_seed + 100
	var hollow := _noise(world_seed + 3, 0.1)
	var ore := _noise(world_seed + 4, 0.28)
	map.portal = Vector2i(CAVE_SIZE.x / 2, CAVE_SIZE.y - 6)
	map.portal_label = "climb out"
	map.spawn = map.portal + Vector2i.DOWN
	for y in map.size.y:
		for x in map.size.x:
			var cell := Vector2i(x, y)
			map.ground[cell] = "cave"
			if x == 0 or y == 0 or x == map.size.x - 1 or y == map.size.y - 1:
				map.objects[cell] = "bedrock"
			elif Vector2(cell - map.portal).length() < 3.5:
				continue
			elif hollow.get_noise_2d(x, y) < 0.08:
				map.objects[cell] = "stone"
				if ore.get_noise_2d(x, y) > 0.18:
					# Better ores lie further from the ladder.
					var far := Vector2(cell - map.portal).length() / CAVE_SIZE.y
					var roll := rng.randf() + far * 0.5
					map.objects[cell] = ("coal" if roll < 0.65 else
							"copper" if roll < 1.0 else "iron")
	map.objects[map.portal] = "ladder"
	return map


## Cells the player can get to from the spawn, mining through things on the way.
static func reachable(map: MapData) -> Dictionary:
	var seen := {map.spawn: true}
	var queue: Array[Vector2i] = [map.spawn]
	var next := 0
	while next < queue.size():
		var cell := queue[next]
		next += 1
		for side in [Vector2i.UP, Vector2i.RIGHT, Vector2i.DOWN, Vector2i.LEFT]:
			if not seen.has(cell + side) and map.is_passable(cell + side):
				seen[cell + side] = true
				queue.append(cell + side)
	return seen


static func _noise(noise_seed: int, frequency: float) -> FastNoiseLite:
	var noise := FastNoiseLite.new()
	noise.seed = noise_seed
	noise.frequency = frequency
	return noise


## Puts the cave mouth a short walk from the spawn, with the ground around it cleared.
static func _put_cave_mouth(map: MapData) -> void:
	# reachable() lists cells nearest first, so the first that fits is the closest.
	for cell: Vector2i in reachable(map):
		if Vector2(cell - map.spawn).length() < 9.0 or not _all_dry(map, cell):
			continue
		map.portal = cell
		map.portal_label = "enter the cave"
		for y in range(-3, 3):
			for x in range(-2, 3):
				map.objects.erase(cell + Vector2i(x, y))
				map.decor.erase(cell + Vector2i(x, y))
		map.objects[cell] = "cave_mouth"
		return
	push_error("No room for a cave mouth on this island")


static func _all_dry(map: MapData, cell: Vector2i) -> bool:
	for y in range(-3, 3):
		for x in range(-2, 3):
			if map.ground.get(cell + Vector2i(x, y), "water") == "water":
				return false
	return true
