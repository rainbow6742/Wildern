extends SceneTree
## Plays the real main scene without a window:
##   godot --headless --path godot --script res://tests/run_tests.gd
## Add "-- maps" or "-- play" to run only one of the two groups.

const SEEDS := 30

var _failures := 0
var _checks := 0
var _main: Node2D


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var only := OS.get_cmdline_user_args()
	if only.is_empty() or "maps" in only:
		_test_catalog()
		_test_maps()
	if only.is_empty() or "play" in only:
		await _test_title()
		await _test_play()
	print("%d checks, %d failed" % [_checks, _failures])
	quit(1 if _failures or not _checks else 0)


func _check(ok: bool, what: String) -> void:
	_checks += 1
	if not ok:
		_failures += 1
		printerr("FAIL: ", what)


## Catches typing mistakes in the tables, which would otherwise only show while playing.
func _test_catalog() -> void:
	for object: String in Catalog.OBJECTS:
		var row: Dictionary = Catalog.OBJECTS[object]
		var sheet := Tiles.sheet(row.sheet)
		var width: int = row.region.position.x + row.region.size.x * row.get("frames", 1)
		_check(sheet.get_width() >= width and sheet.get_height() >= row.region.end.y,
				object + " lies inside its sheet")
		if row.has("seconds"):
			_check(Catalog.ITEMS.has(row.drop) and row.amount > 0, object + " drops an item")
	for ground: String in Catalog.DIGGABLE:
		var row: Dictionary = Catalog.DIGGABLE[ground]
		_check(Catalog.ITEMS.has(row.drop) and row.amount > 0, ground + " drops an item")
		_check(WorldMap.PLAIN_GROUND.has(row.becomes), ground + " can be drawn when dug up")
	for item: String in Catalog.ITEMS:
		var row: Dictionary = Catalog.ITEMS[item]
		_check(not row.has("places") or Catalog.OBJECTS.has(row.places), item + " can be placed")
	_check(Tiles.sheet("items").get_width() == Catalog.ITEMS.size() * 16, "every item has an icon")


func _test_maps() -> void:
	for world_seed in range(1, SEEDS + 1):
		var island := MapGenerator.island(world_seed)
		var label := "island %d: " % world_seed
		_check(island.objects.get(island.portal) == "cave_mouth", label + "has a cave mouth")
		var near := MapGenerator.reachable(island)
		_check(near.has(island.portal + Vector2i.DOWN), label + "cave can be reached")
		_check(near.size() > 800, label + "has room to explore (%d cells)" % near.size())
		_check(not island.objects.has(island.spawn), label + "spawn is free")
		_check(island.objects.values().any(Catalog.is_tree), label + "has trees")
		var edge_is_water := true
		for i in island.size.x:
			for cell in [Vector2i(i, 0), Vector2i(i, island.size.y - 1), Vector2i(0, i),
					Vector2i(island.size.x - 1, i)]:
				edge_is_water = edge_is_water and island.ground[cell] == "water"
		_check(edge_is_water, label + "is surrounded by water")

		var cave := MapGenerator.cave(world_seed)
		label = "cave %d: " % world_seed
		for ore in ["coal", "copper", "iron"]:
			_check(cave.objects.values().has(ore), label + "has " + ore)
		_check(not cave.objects.has(cave.spawn), label + "arrival is free")
	_check(MapGenerator.island(7).objects == MapGenerator.island(7).objects, "seed repeats")


func _frames(count: int) -> void:
	for _i in count:
		await physics_frame


func _walk(action: String, frames := 30) -> Vector2:
	var start: Vector2 = _main.player.position
	Input.action_press(action)
	await _frames(frames)
	Input.action_release(action)
	await _frames(2)
	return _main.player.position - start


func _test_title() -> void:
	var title: Title = load(ProjectSettings.get_setting("application/run/main_scene")).instantiate()
	root.add_child(title)
	await _frames(3)
	_check(title.play_button.has_focus(), "Enter starts the game from the title screen")
	var before := title.camera.position
	await _frames(30)
	_check(title.camera.position != before, "the island drifts by behind the title")
	title.play_button.pressed.emit()
	await _frames(3)
	_check(current_scene != null and current_scene.scene_file_path == "res://scenes/main.tscn",
			"Play opens the game")
	title.queue_free()
	unload_current_scene()
	await _frames(2)


func _test_play() -> void:
	_main = load("res://scenes/main.tscn").instantiate()
	_main.world_seed = 7
	root.add_child(_main)
	await _frames(3)
	var player: Player = _main.player
	var spawn: Vector2i = _main.map.data.spawn
	var home: Vector2 = _main.map.center_of(spawn)

	for move in [["move_right", Vector2.RIGHT, "side"], ["move_left", Vector2.LEFT, "side"],
			["move_up", Vector2.UP, "up"], ["move_down", Vector2.DOWN, "down"]]:
		player.position = home
		var moved: Vector2 = await _walk(move[0])
		_check(moved.normalized().dot(move[1]) > 0.99 and moved.length() > 30.0,
				"%s moves the right way, got %s" % [move[0], moved])
		_check(player.sprite.animation == "idle_" + move[2], "%s ends facing %s, got %s"
				% [move[0], move[2], player.sprite.animation])
	_check(InputMap.action_has_event("move_up", _key(KEY_W)), "W moves up")
	_check(InputMap.action_has_event("interact", _key(KEY_E)), "E interacts")

	# Diagonals must not be faster.
	player.position = home
	Input.action_press("move_right")
	var diagonal := await _walk("move_down")
	Input.action_release("move_right")
	_check(diagonal.length() < Player.SPEED * 0.6, "diagonal speed, got %s" % diagonal)
	await _frames(2)

	# A placed block stops the player, and mining it gives it back.
	player.position = home
	var cell := spawn + Vector2i(2, 0)
	_main.selected = "planks"
	_check(not _main.place(spawn), "cannot place on the player")
	_check(not _main.place(spawn + Vector2i(9, 0)), "cannot place far away")
	_check(_main.place(cell), "places planks")
	_check(_main.inventory.planks == 19, "placing uses one up")
	await _frames(2)
	await _walk("move_right", 60)
	_check(player.position.x < home.x + 24.0, "planks block the way, at %s" % player.position)
	_main.mine(cell, 0.3)
	_check(player.using and _main.map.data.objects.has(cell), "mining takes time")
	_main.mine(cell, 0.3)
	_check(not _main.map.data.objects.has(cell), "mining removes the block")
	_check(_main.inventory.planks == 20, "mining gives the block back")
	await _frames(2)
	await _walk("move_right", 60)
	_check(player.position.x > home.x + 40.0, "the way is free again")

	# The same with real key and mouse events. Only works headless: with a window, Godot
	# reads the position of the actual mouse pointer instead.
	if DisplayServer.get_name() == "headless":
		player.position = home
		_main.camera.reset_smoothing()
		await _frames(3)
		var at: Vector2 = (root.get_final_transform() * root.get_canvas_transform()
				* _main.map.center_of(cell))
		var motion := InputEventMouseMotion.new()
		motion.position = at
		motion.global_position = at
		Input.parse_input_event(motion)
		var seven := _key(KEY_7)
		seven.pressed = true
		Input.parse_input_event(seven)
		await _frames(2)
		_check(_main.selected == "torch", "7 selects the torch")
		_main.selected = Catalog.ITEMS.keys().back()
		_click(at, MOUSE_BUTTON_WHEEL_DOWN, true)
		await _frames(2)
		_check(_main.selected == "wood", "the wheel goes round to the first item")
		_main.selected = "dirt"
		_click(at, MOUSE_BUTTON_WHEEL_UP, true)
		await _frames(2)
		_check(_main.selected == "torch", "the wheel goes back")
		_click(at, MOUSE_BUTTON_RIGHT, true)
		await _frames(2)
		_click(at, MOUSE_BUTTON_RIGHT, false)
		_check(_main.map.data.objects.get(cell) == "torch", "right click places")
		_click(at, MOUSE_BUTTON_LEFT, true)
		await _frames(30)
		_click(at, MOUSE_BUTTON_LEFT, false)
		await _frames(2)
		_check(not _main.map.data.objects.has(cell), "holding left click mines")
		_check(not player.using, "letting go stops the tool")
		_check(_main.map.data.ground[cell] == "grass", "mining on does not dig up the ground")
		_click(at, MOUSE_BUTTON_LEFT, true)
		await _frames(40)
		_click(at, MOUSE_BUTTON_LEFT, false)
		await _frames(2)
		_check(_main.map.data.ground[cell] == "dirt", "a new click digs up the ground")
		_main.selected = "planks"

	# Digging up ground works once per cell, and not in water or below things.
	player.position = home
	var data: MapData = _main.map.data
	var spot := spawn + Vector2i(1, 1)
	data.ground[spot] = "grass"
	data.decor[spot] = 0
	_main.inventory.dirt = 0
	_main.mine(spot, 0.2)
	_check(data.ground[spot] == "grass", "digging takes time")
	_main.mine(spot, 0.2)
	_check(data.ground[spot] == "dirt" and _main.inventory.dirt == 1, "grass gives dirt")
	_check(not data.decor.has(spot), "digging removes flowers")
	_main.mine(spot, 9.0)
	_check(_main.inventory.dirt == 1, "ground can be dug up only once")
	data.ground[spot] = "grass"
	_main.mine(spot, 0.3)
	_main.selected = "dirt"
	_check(_main.place(spot), "places dirt")
	_main.mine(spot, 0.1)
	_check(data.objects.has(spot), "a block placed while digging starts from zero")
	data.ground[spot] = "dirt"
	_main.mine(spot, 9.0)
	_check(_main.inventory.dirt == 1 and not data.objects.has(spot), "dirt can be mined again")
	data.ground[spot] = "sand"
	_main.mine(spot, 9.0)
	_check(_main.inventory.sand == 1, "sand gives sand")
	data.ground[spot] = "water"
	_check(not data.can_dig(spot), "water cannot be dug up")
	data.ground[spot] = "dirt"
	_main.mine(spawn + Vector2i(9, 0), 9.0)
	_check(data.ground[spawn + Vector2i(9, 0)] != "dirt", "cannot dig far away")
	_main.selected = "planks"

	# Trees give wood, and can be clicked on their leaves.
	var tree := spawn + Vector2i(0, 2)
	player.position = home
	_main.map.put(tree, "tree")
	var leaves: Vector2 = _main.map.center_of(tree) + Vector2(0, -28)
	_check(_main.map.mining_target(leaves) == tree, "leaves belong to the tree")
	var layer: TileMapLayer = _main.map._objects
	_main.map.fade_trees_over(_main.map.center_of(tree) + Vector2(0, -14))
	_check(layer.get_cell_alternative_tile(tree) == Tiles.FADED, "a tree fades over the player")
	_main.map.fade_trees_over(_main.map.center_of(tree) + Vector2(0, 14))
	_check(layer.get_cell_alternative_tile(tree) == 0, "and is solid again in front of it")
	_check(Lights.strength(Color.WHITE) == 0.0 and Lights.strength(Lights.CAVE_COLOR) == 1.0,
			"lights only show in the dark")
	_main.mine(tree, 2.0)
	_check(_main.inventory.wood == 3, "tree gives wood")

	# Into the cave and back; changes stay.
	_main.place(cell)
	player.position = _main.map.center_of(_main.map.data.portal + Vector2i.DOWN)
	_check(_main.near_portal(), "cave mouth is in reach from below")
	_check(not _main.map.data.can_place(_main.map.data.portal + Vector2i.DOWN),
			"the way in cannot be blocked")
	await _main.travel()
	_check(_main.map == _main.maps.cave, "enters the cave")
	_check(_main.near_portal(), "arrives at the ladder")
	_check(_main.tint.color == Lights.CAVE_COLOR, "the cave is dark")
	_main.selected = "torch"
	_check(_main.place(_main.map.data.portal + Vector2i(2, 1)), "places a torch")
	var stones: int = _main.inventory.stone
	_main.mine(_main.map.data.portal + Vector2i(1, 1), 9.0)
	_check(_main.inventory.stone == stones + 1, "the cave floor gives stone")
	await _main.travel()
	_check(_main.map == _main.maps.island, "comes back out")
	_check(_main.map.data.objects.get(cell) == "planks", "the island is as it was left")
	await _frames(2)
	_main.queue_free()
	await _frames(2)


func _key(code: Key) -> InputEventKey:
	var event := InputEventKey.new()
	event.physical_keycode = code
	return event


func _click(at: Vector2, button: MouseButton, pressed: bool) -> void:
	var event := InputEventMouseButton.new()
	event.button_index = button
	event.pressed = pressed
	event.position = at
	event.global_position = at
	Input.parse_input_event(event)
