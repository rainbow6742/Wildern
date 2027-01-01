class_name WorldMap
extends Node2D
## Shows one MapData and keeps the picture in step when the map changes.

var data: MapData
## Holds everything that overlaps by depth; the player goes in here too.
var sorted := Node2D.new()

var _ground := TileMapLayer.new()
var _decor := TileMapLayer.new()
var _objects := TileMapLayer.new()
var _lights := {}
var _faded: Array[Vector2i] = []


func _init(map_data: MapData) -> void:
	data = map_data
	var ground_tiles := Tiles.ground_set()
	_ground.tile_set = ground_tiles
	_decor.tile_set = ground_tiles
	_objects.tile_set = Tiles.object_set()
	sorted.y_sort_enabled = true
	_objects.y_sort_enabled = true
	add_child(_ground)
	add_child(_decor)
	add_child(sorted)
	sorted.add_child(_objects)
	for cell: Vector2i in data.ground:
		_draw_ground(cell)
	for cell: Vector2i in data.decor:
		_decor.set_cell(cell, Tiles.GROUND_SHEETS.find("decor"), Vector2i(data.decor[cell], 0))
	for cell: Vector2i in data.objects:
		_draw_object(cell)


func cell_at(at: Vector2) -> Vector2i:
	return _ground.local_to_map(at)


func center_of(cell: Vector2i) -> Vector2:
	return _ground.map_to_local(cell)


## The cell a click is meant for. Trees are taller than their cell, so the whole tree counts.
func mining_target(at: Vector2) -> Vector2i:
	var cell := cell_at(at)
	if data.objects.has(cell):
		return cell
	for down in [1, 2]:
		var below := cell + Vector2i(0, down)
		if Catalog.is_tree(data.objects.get(below, "")):
			return below
	return cell


func put(cell: Vector2i, object: String) -> void:
	data.objects[cell] = object
	data.decor.erase(cell)
	_decor.erase_cell(cell)
	_draw_object(cell)


## Takes the object off the map and returns its name.
func remove(cell: Vector2i) -> String:
	var object: String = data.objects[cell]
	data.objects.erase(cell)
	_objects.erase_cell(cell)
	if _lights.has(cell):
		_lights[cell].queue_free()
		_lights.erase(cell)
	return object


func set_light_strength(strength: float) -> void:
	for light: PointLight2D in _lights.values():
		light.energy = strength


## Makes the trees that would hide someone standing at a spot see-through.
func fade_trees_over(at: Vector2) -> void:
	var hiding: Array[Vector2i] = []
	for y in range(0, 3):
		for x in range(-1, 2):
			var cell := cell_at(at) + Vector2i(x, y)
			var away := center_of(cell) - at
			if (Catalog.is_tree(data.objects.get(cell, "")) and away.y > 0.0 and away.y < 40.0
					and absf(away.x) < 18.0):
				hiding.append(cell)
	if hiding == _faded:
		return
	for cell in _faded:
		if Catalog.is_tree(data.objects.get(cell, "")):
			_draw_object(cell)
	for cell in hiding:
		_objects.set_cell(cell, Tiles.object_id(data.objects[cell]), Vector2i.ZERO, Tiles.FADED)
	_faded = hiding


func _draw_ground(cell: Vector2i) -> void:
	var ground: String = data.ground[cell]
	match ground:
		"grass", "cave":
			# Mostly the plain tile, so the detailed ones stand out.
			var roll := absi(hash(cell)) % 10
			var column := (maxi(0, roll - 6) if ground == "grass" else 4 + maxi(0, roll - 7))
			_ground.set_cell(cell, 0, Vector2i(column, 0))
		_:
			_ground.set_cell(cell, Tiles.GROUND_SHEETS.find(ground),
					Vector2i(data.edge_mask(cell), 0))


func _draw_object(cell: Vector2i) -> void:
	var object: String = data.objects[cell]
	_objects.set_cell(cell, Tiles.object_id(object), Vector2i.ZERO)
	if Catalog.OBJECTS[object].has("light"):
		var light := Lights.make(Catalog.OBJECTS[object].light, 72.0)
		light.position = center_of(cell) + Vector2(0, -6)
		_lights[cell] = light
		add_child(light)
