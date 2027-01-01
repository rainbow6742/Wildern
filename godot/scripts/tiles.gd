class_name Tiles
## Builds the TileSets from the sheets in assets/ and the tables in Catalog.

const GROUND_SHEETS := ["ground", "sand", "water", "decor"]
const WATER_FRAMES := 4
## Alternative of the tree tiles that is see-through.
const FADED := 1


static func sheet(sheet_name: String) -> Texture2D:
	return load("res://assets/%s.png" % sheet_name)


## Source ids are the positions in GROUND_SHEETS.
static func ground_set() -> TileSet:
	var tiles := _empty_set()
	for id in GROUND_SHEETS.size():
		var source := TileSetAtlasSource.new()
		source.texture = sheet(GROUND_SHEETS[id])
		source.texture_region_size = Vector2i.ONE * Catalog.TILE
		tiles.add_source(source, id)
		for column in source.texture.get_width() / Catalog.TILE:
			var at := Vector2i(column, 0)
			source.create_tile(at)
			if GROUND_SHEETS[id] == "water":
				source.set_tile_animation_columns(at, 1)
				source.set_tile_animation_frames_count(at, WATER_FRAMES)
				source.set_tile_animation_speed(at, 3.0)
				_make_solid(source.get_tile_data(at, 0), Vector2.ONE * Catalog.TILE)
	return tiles


## One source per object; source ids are the positions in Catalog.OBJECTS.
static func object_set() -> TileSet:
	var tiles := _empty_set()
	for object_name: String in Catalog.OBJECTS:
		var object: Dictionary = Catalog.OBJECTS[object_name]
		var region: Rect2i = object.region
		var source := TileSetAtlasSource.new()
		source.texture = sheet(object.sheet)
		source.margins = region.position
		source.texture_region_size = region.size
		tiles.add_source(source, object_id(object_name))
		source.create_tile(Vector2i.ZERO)
		if object.has("frames"):
			source.set_tile_animation_frames_count(Vector2i.ZERO, object.frames)
			source.set_tile_animation_speed(Vector2i.ZERO, 8.0)
		_set_up_object(source.get_tile_data(Vector2i.ZERO, 0), object)
		if Catalog.is_tree(object_name):
			source.create_alternative_tile(Vector2i.ZERO, FADED)
			var faded := source.get_tile_data(Vector2i.ZERO, FADED)
			_set_up_object(faded, object)
			faded.modulate.a = 0.4
	return tiles


static func ground_id(sheet_name: String) -> int:
	return GROUND_SHEETS.find(sheet_name)


static func object_id(object: String) -> int:
	return Catalog.OBJECTS.keys().find(object)


static func _empty_set() -> TileSet:
	var tiles := TileSet.new()
	tiles.tile_size = Vector2i.ONE * Catalog.TILE
	tiles.add_physics_layer()
	return tiles


static func _set_up_object(tile: TileData, object: Dictionary) -> void:
	# Tall pictures are centred on the cell by default; this stands them on it instead.
	tile.texture_origin = Vector2i(0, (object.region.size.y - Catalog.TILE) / 2)
	if object.has("body"):
		_make_solid(tile, object.body)


static func _make_solid(tile: TileData, size: Vector2) -> void:
	var half := size / 2
	tile.add_collision_polygon(0)
	tile.set_collision_polygon_points(0, 0, PackedVector2Array([
		-half, Vector2(half.x, -half.y), half, Vector2(-half.x, half.y)]))
