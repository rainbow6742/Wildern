extends Node2D
## Runs the game: holds the maps, and turns input into mining, placing and travelling.

const REACH := 2.6 * Catalog.TILE

## 0 picks a random world.
@export var world_seed := 0

var maps := {}
var map: WorldMap
var inventory := {}
var selected := "planks"
## Seconds since the first sunrise.
var time := 20.0

var _mining_cell := Vector2i.MAX
var _mining_time := 0.0
## Whether the mouse button went down on bare ground. Otherwise holding it a little too long
## after felling a tree would dig up the ground below.
var _digging := false
var _travelling := false

@onready var player: Player = $Player
@onready var camera: Camera2D = $Player/Camera
@onready var marker: TargetMarker = $Marker
@onready var tint: CanvasModulate = $Tint
@onready var hud: Hud = $Screen/Hud
@onready var curtain: ColorRect = $Screen/Curtain


func _ready() -> void:
	if world_seed == 0:
		world_seed = randi_range(1, 999999)
	maps = {
		"island": WorldMap.new(MapGenerator.island(world_seed)),
		"cave": WorldMap.new(MapGenerator.cave(world_seed)),
	}
	for item: String in Catalog.ITEMS:
		inventory[item] = Catalog.STARTER_ITEMS.get(item, 0)
	show_map("island", maps.island.data.spawn)


func _exit_tree() -> void:
	# Maps that are not on screen are outside the tree, so nothing else frees them.
	for other: WorldMap in maps.values():
		if other != map:
			other.free()


func _process(delta: float) -> void:
	time += delta
	tint.color = Lights.sky_color(time) if map.data.has_sky else Lights.CAVE_COLOR
	var strength := Lights.strength(tint.color)
	map.set_light_strength(strength)
	player.set_light_strength(strength)
	map.fade_trees_over(player.position)
	_update_mining(delta)
	_update_hud()


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("fullscreen"):
		Fullscreen.toggle(get_window())
	elif event.is_action_pressed("interact") and near_portal():
		travel()
	elif event.is_action_pressed("place") and not _travelling:
		place(map.cell_at(get_global_mouse_position()))
	elif event is InputEventKey and event.pressed:
		var index: int = event.physical_keycode - KEY_1
		if index >= 0 and index < Catalog.ITEMS.size():
			selected = Catalog.ITEMS.keys()[index]
	elif event is InputEventMouseButton and event.pressed:
		if event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			_select_next(1)
		elif event.button_index == MOUSE_BUTTON_WHEEL_UP:
			_select_next(-1)


func show_map(map_name: String, cell: Vector2i) -> void:
	player.get_parent().remove_child(player)
	if map:
		remove_child(map)
	map = maps[map_name]
	add_child(map)
	map.sorted.add_child(player)
	player.position = map.center_of(cell)
	player.velocity = Vector2.ZERO
	camera.limit_right = map.data.size.x * Catalog.TILE
	camera.limit_bottom = map.data.size.y * Catalog.TILE
	camera.reset_smoothing()
	stop_mining()


func near_portal() -> bool:
	return player.position.distance_to(map.center_of(map.data.portal)) < 1.9 * Catalog.TILE


## Goes through the cave mouth or up the ladder, behind a short fade.
func travel() -> void:
	if _travelling:
		return
	_travelling = true
	player.controls_enabled = false
	stop_mining()
	var target := "cave" if map == maps.island else "island"
	await create_tween().tween_property(curtain, "color:a", 1.0, 0.2).finished
	show_map(target, maps[target].data.portal + Vector2i.DOWN)
	player.facing = Vector2i.DOWN
	await create_tween().tween_property(curtain, "color:a", 0.0, 0.25).finished
	player.controls_enabled = true
	_travelling = false


func in_reach(cell: Vector2i) -> bool:
	return player.position.distance_to(map.center_of(cell)) <= REACH


func can_place(cell: Vector2i) -> bool:
	var item: Dictionary = Catalog.ITEMS[selected]
	if not (item.has("places") and inventory[selected] > 0 and in_reach(cell)
			and map.data.can_place(cell)):
		return false
	var area := Rect2(map.center_of(cell) - Vector2.ONE * Catalog.TILE / 2.0,
			Vector2.ONE * Catalog.TILE)
	return not (Catalog.OBJECTS[item.places].has("body")
			and area.intersects(player.footprint()))


func place(cell: Vector2i) -> bool:
	if not can_place(cell):
		return false
	if cell == _mining_cell:
		stop_mining()  # Time spent on the ground does not count for the new block.
	map.put(cell, Catalog.ITEMS[selected].places)
	inventory[selected] -= 1
	return true


## Works on what stands on a cell, or on its ground if it is empty. Call it every frame while
## the player keeps going.
func mine(cell: Vector2i, delta: float) -> void:
	var work := _work_at(cell)
	if work.is_empty() or not in_reach(cell):
		stop_mining()
		return
	if cell != _mining_cell:
		_mining_cell = cell
		_mining_time = 0.0
	player.using = true
	player.face_towards(map.center_of(cell))
	_mining_time += delta
	if _mining_time < work.seconds:
		return
	if map.data.can_mine(cell):
		map.remove(cell)
	else:
		map.dig(cell)
	inventory[work.drop] += work.amount
	hud.say("+%d %s" % [work.amount, Catalog.ITEMS[work.drop].label])
	_burst(map.center_of(cell), Catalog.ITEMS[work.drop].color)
	stop_mining()


func stop_mining() -> void:
	_mining_cell = Vector2i.MAX
	_mining_time = 0.0
	player.using = false


## The Catalog row with the time and drop for mining a cell; empty if there is nothing to mine.
func _work_at(cell: Vector2i) -> Dictionary:
	if map.data.can_mine(cell):
		return Catalog.OBJECTS[map.data.objects[cell]]
	if map.data.can_dig(cell):
		return Catalog.DIGGABLE[map.data.ground[cell]]
	return {}


func _select_next(step: int) -> void:
	var names := Catalog.ITEMS.keys()
	selected = names[posmod(names.find(selected) + step, names.size())]


func _update_mining(delta: float) -> void:
	var mouse := get_global_mouse_position()
	var cell := map.mining_target(mouse)
	if Input.is_action_just_pressed("mine"):
		_digging = map.data.can_dig(cell)
	if (Input.is_action_pressed("mine") and not _travelling
			and (_digging or not map.data.can_dig(cell))):
		mine(cell, delta)
	elif player.using:
		stop_mining()

	var minable := map.data.can_mine(cell)
	if not minable:
		cell = map.cell_at(mouse)
	var diggable := map.data.can_dig(cell) and in_reach(cell)
	marker.visible = not _travelling and (minable or diggable or can_place(cell))
	var progress := 0.0
	if cell == _mining_cell:
		progress = _mining_time / _work_at(cell).seconds
	marker.show_at(map.center_of(cell), in_reach(cell), progress)


func _update_hud() -> void:
	hud.counts = inventory
	hud.selected = selected
	hud.hint = "E: " + map.data.portal_label if near_portal() else ""
	# Sunrise is at 6:00, and day and night are equally long.
	var minutes := int(fposmod(time / Lights.CYCLE_SECONDS + 0.25, 1.0) * 1440.0)
	hud.clock = "%02d:%02d" % [minutes / 60, minutes % 60 / 10 * 10]


func _burst(at: Vector2, color: Color) -> void:
	var bits := CPUParticles2D.new()
	bits.position = at
	bits.z_index = 1
	bits.amount = 10
	bits.lifetime = 0.45
	bits.one_shot = true
	bits.explosiveness = 1.0
	bits.direction = Vector2.UP
	bits.spread = 70.0
	bits.gravity = Vector2(0, 220)
	bits.initial_velocity_min = 30.0
	bits.initial_velocity_max = 70.0
	bits.scale_amount_min = 1.0
	bits.scale_amount_max = 2.5
	bits.color = color
	bits.finished.connect(bits.queue_free)
	map.add_child(bits)
	bits.emitting = true
