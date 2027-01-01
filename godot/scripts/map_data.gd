class_name MapData
## A map as plain data, without any nodes, so it can be generated, tested and saved on its own.

var size: Vector2i
## Ground name per cell: "grass", "sand", "water" or "cave".
var ground := {}
## Object name per cell, see Catalog.OBJECTS. Empty cells are left out.
var objects := {}
## Flowers and such per cell, as a column in decor.png.
var decor := {}
var spawn: Vector2i
## The cell that leads to the other map.
var portal: Vector2i
var portal_label := ""
## Fixed light for maps without a sky; maps with one follow the time of day.
var has_sky := true


func _init(map_size: Vector2i) -> void:
	size = map_size


func is_inside(cell: Vector2i) -> bool:
	return Rect2i(Vector2i.ZERO, size).has_point(cell)


## Whether something can be put on the cell. The way in and out always stays free.
func can_place(cell: Vector2i) -> bool:
	return (is_inside(cell) and ground[cell] != "water" and not objects.has(cell)
			and not _near_portal(cell))


func can_mine(cell: Vector2i) -> bool:
	return objects.has(cell) and Catalog.OBJECTS[objects[cell]].has("seconds")


## Whether an object could be stood on this cell's place once it is mined; only water
## and unbreakable objects stop the player for good.
func is_passable(cell: Vector2i) -> bool:
	return (is_inside(cell) and ground[cell] != "water"
			and (not objects.has(cell) or can_mine(cell) or cell == portal))


func _near_portal(cell: Vector2i) -> bool:
	var away := (cell - portal).abs()
	return maxi(away.x, away.y) <= 1


## Which sides (N1 E2 S4 W8) have other ground than this cell; picks the shore tile.
func edge_mask(cell: Vector2i) -> int:
	var mask := 0
	var sides := [Vector2i.UP, Vector2i.RIGHT, Vector2i.DOWN, Vector2i.LEFT]
	for i in 4:
		var near: String = ground.get(cell + sides[i], ground[cell])
		# Sand only gives way to grass; the water tile draws the shore between the two.
		if near != ground[cell] and not (ground[cell] == "sand" and near == "water"):
			mask |= 1 << i
	return mask
