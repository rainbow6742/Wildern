class_name MapData
## A map as plain data, without any nodes, so it can be generated, tested and saved on its own.

## Clockwise from the top; edge_mask() counts on this order.
const SIDES: Array[Vector2i] = [Vector2i.UP, Vector2i.RIGHT, Vector2i.DOWN, Vector2i.LEFT]

var size: Vector2i
## Ground name per cell: "grass", "sand", "water" or "cave", and "dirt" or "cave_dug"
## where it was dug up.
var ground := {}
## Object name per cell, see Catalog.OBJECTS. Empty cells are left out.
var objects := {}
## Flowers and such per cell, as a column in decor.png.
var decor := {}
var spawn: Vector2i
## The cell that leads to the other map.
var portal: Vector2i
var portal_label := ""
## Maps with a sky follow the time of day; the others are always dark.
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


## Whether the ground itself can be dug up. Whatever stands on it has to go first.
func can_dig(cell: Vector2i) -> bool:
	return is_inside(cell) and not objects.has(cell) and Catalog.DIGGABLE.has(ground[cell])


## Whether the player can get onto the cell, mining it free if needed. Only water and
## unbreakable objects stop them for good.
func is_passable(cell: Vector2i) -> bool:
	return (is_inside(cell) and ground[cell] != "water"
			and (not objects.has(cell) or can_mine(cell) or cell == portal))


func _near_portal(cell: Vector2i) -> bool:
	var away := (cell - portal).abs()
	return maxi(away.x, away.y) <= 1


## Which sides (N1 E2 S4 W8) have other ground than this cell; picks the shore tile.
func edge_mask(cell: Vector2i) -> int:
	var mask := 0
	for i in 4:
		var near: String = ground.get(cell + SIDES[i], ground[cell])
		# Sand only gives way to grass: the water tile draws the shore between the two, and
		# dug up ground has a straight edge.
		if near != ground[cell] and not (ground[cell] == "sand" and near != "grass"):
			mask |= 1 << i
	return mask
