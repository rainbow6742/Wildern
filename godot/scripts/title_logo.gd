class_name TitleLogo
extends Control
## The name of the game in blocks, with grass on top like the ground it is about.

const BLOCK := 5
const LETTERS: Array[String] = [
	"#...#..###..#......###....#####..####...#...#",
	"#...#...#...#......#..#...#......#...#..##..#",
	"#...#...#...#......#...#..#......#...#..##..#",
	"#...#...#...#......#...#..####...####...#.#.#",
	"#.#.#...#...#......#...#..#......#.#....#..##",
	"#.#.#...#...#......#..#...#......#..#...#..##",
	".#.#...###..#####..###....#####..#...#..#...#",
]
const OUTLINE := Color(0.13, 0.12, 0.17)
const GRASS := Color(0.49, 0.75, 0.33)
const SUNLIT := Color(0.97, 0.87, 0.6)
const SHADED := Color(0.82, 0.58, 0.32)


func _init() -> void:
	custom_minimum_size = Vector2(LETTERS[0].length(), LETTERS.size()) * BLOCK


func _draw() -> void:
	var blocks: Array[Rect2] = []
	var colors: Array[Color] = []
	var left := floorf((size.x - custom_minimum_size.x) / 2.0)
	for row in LETTERS.size():
		for column in LETTERS[row].length():
			if LETTERS[row][column] == "#":
				blocks.append(Rect2(left + column * BLOCK, row * BLOCK, BLOCK, BLOCK))
				colors.append(GRASS if row == 0
						else SUNLIT.lerp(SHADED, row / float(LETTERS.size() - 1)))
	# All outlines first, so that they do not cover the neighbouring blocks.
	for block in blocks:
		draw_rect(block.grow(2).grow_side(SIDE_BOTTOM, 2), OUTLINE)
	for i in blocks.size():
		draw_rect(blocks[i], colors[i])
