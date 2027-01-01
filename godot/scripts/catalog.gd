class_name Catalog
## The game's data tables: what can stand on the map, and what can be carried.

const TILE := 16

## Things that stand on a map cell.
##   sheet, region  where the picture is; its bottom middle sits on the cell
##   frames         animation frames, side by side in the sheet
##   body           size of the solid part, centred on the cell (left out: walk through)
##   seconds        time to mine (left out: cannot be mined)
##   drop, amount   what mining gives
##   light          colour of the light it gives off
const OBJECTS := {
	"tree": {"sheet": "trees", "region": Rect2i(0, 0, 32, 48), "body": Vector2(10, 10),
		"seconds": 1.2, "drop": "wood", "amount": 3},
	"tree_light": {"sheet": "trees", "region": Rect2i(32, 0, 32, 48), "body": Vector2(10, 10),
		"seconds": 1.2, "drop": "wood", "amount": 3},
	"stone": {"sheet": "blocks", "region": Rect2i(0, 0, 16, 28), "body": Vector2(16, 16),
		"seconds": 0.7, "drop": "stone", "amount": 1},
	"coal": {"sheet": "blocks", "region": Rect2i(16, 0, 16, 28), "body": Vector2(16, 16),
		"seconds": 1.0, "drop": "coal", "amount": 1},
	"copper": {"sheet": "blocks", "region": Rect2i(32, 0, 16, 28), "body": Vector2(16, 16),
		"seconds": 1.2, "drop": "copper", "amount": 1},
	"iron": {"sheet": "blocks", "region": Rect2i(48, 0, 16, 28), "body": Vector2(16, 16),
		"seconds": 1.4, "drop": "iron", "amount": 1},
	"planks": {"sheet": "blocks", "region": Rect2i(64, 0, 16, 28), "body": Vector2(16, 16),
		"seconds": 0.5, "drop": "planks", "amount": 1},
	"wood": {"sheet": "blocks", "region": Rect2i(80, 0, 16, 28), "body": Vector2(16, 16),
		"seconds": 0.6, "drop": "wood", "amount": 1},
	"bedrock": {"sheet": "blocks", "region": Rect2i(96, 0, 16, 28), "body": Vector2(16, 16)},
	"torch": {"sheet": "torch", "region": Rect2i(0, 0, 16, 28), "frames": 4,
		"seconds": 0.1, "drop": "torch", "amount": 1, "light": Color(1.0, 0.72, 0.4)},
	"cave_mouth": {"sheet": "cave_mouth", "region": Rect2i(0, 0, 48, 40), "body": Vector2(48, 16)},
	"ladder": {"sheet": "blocks", "region": Rect2i(112, 0, 16, 28)},
	"dirt": {"sheet": "blocks", "region": Rect2i(128, 0, 16, 28), "body": Vector2(16, 16),
		"seconds": 0.32, "drop": "dirt", "amount": 1},
	"sand": {"sheet": "blocks", "region": Rect2i(144, 0, 16, 28), "body": Vector2(16, 16),
		"seconds": 0.24, "drop": "sand", "amount": 1},
}

## Ground that can be dug up, once per cell. Ground that is not listed stays as it is.
##   seconds, drop, amount   as for objects
##   becomes                 the ground that is left
const DIGGABLE := {
	"grass": {"seconds": 0.32, "drop": "dirt", "amount": 1, "becomes": "dirt"},
	"sand": {"seconds": 0.24, "drop": "sand", "amount": 1, "becomes": "dirt"},
	"cave": {"seconds": 0.7, "drop": "stone", "amount": 1, "becomes": "cave_dug"},
}

## Items in hotbar order; the order is also their column in items.png.
## "places" names the object that a right click puts down.
const ITEMS := {
	"wood": {"label": "Wood", "color": Color8(142, 96, 52), "places": "wood"},
	"stone": {"label": "Stone", "color": Color8(126, 130, 137), "places": "stone"},
	"coal": {"label": "Coal", "color": Color8(47, 48, 51)},
	"copper": {"label": "Copper", "color": Color8(192, 111, 66)},
	"iron": {"label": "Iron", "color": Color8(226, 184, 152)},
	"planks": {"label": "Planks", "color": Color8(187, 139, 77), "places": "planks"},
	"torch": {"label": "Torch", "color": Color8(246, 190, 74), "places": "torch"},
	"dirt": {"label": "Dirt", "color": Color8(125, 83, 48), "places": "dirt"},
	"sand": {"label": "Sand", "color": Color8(222, 201, 134), "places": "sand"},
}

## Crafting is not in the prototype yet, so the player starts with something to build with.
const STARTER_ITEMS := {"planks": 20, "torch": 10}


## Trees are taller than the rest: they can be clicked on their leaves, and fade when they
## hide the player. Also takes "", for an empty cell.
static func is_tree(object: String) -> bool:
	return object.begins_with("tree")
