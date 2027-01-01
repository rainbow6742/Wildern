class_name Hud
extends Control
## Hotbar, clock, messages and the hint above the hotbar.

const SLOT := 20
const TEXT_SIZE := 8

var counts := {}
var selected := ""
var clock := ""
var hint := ""

# Kept here because drawing does not hold on to the texture by itself.
var _icons := Tiles.sheet("items")
var _message := ""
var _message_left := 0.0


func say(message: String) -> void:
	_message = message
	_message_left = 2.0


func _process(delta: float) -> void:
	_message_left = maxf(0.0, _message_left - delta)
	queue_redraw()


func _slot_rect(index: int) -> Rect2:
	var width := Catalog.ITEMS.size() * SLOT
	return Rect2(floorf((size.x - width) / 2.0) + index * SLOT, size.y - SLOT - 6, SLOT, SLOT)


func _draw() -> void:
	var names := Catalog.ITEMS.keys()
	var bar := _slot_rect(0)
	bar.size.x *= names.size()
	draw_rect(bar.grow(2), Color(0.13, 0.12, 0.17, 0.85))
	for i in names.size():
		var slot := _slot_rect(i)
		var count: int = counts.get(names[i], 0)
		draw_rect(slot.grow(-1), Color(0.27, 0.25, 0.32, 0.9))
		if names[i] == selected:
			draw_rect(slot.grow(-0.5), Color(1.0, 0.86, 0.4), false, 1.0)
		draw_texture_rect_region(_icons, Rect2(slot.position + Vector2(2, 1),
				Vector2(16, 16)), Rect2(i * 16, 0, 16, 16),
				Color.WHITE if count else Color(1, 1, 1, 0.25))
		_text(slot.position + Vector2(2, 7), str(i + 1), Color(1, 1, 1, 0.55), 5)
		if count:
			_text(slot.end - Vector2(2, 2), str(count), Color.WHITE, 7, HORIZONTAL_ALIGNMENT_RIGHT)
	var middle := size.x / 2.0
	_text(Vector2(middle, bar.position.y - 7), hint if hint else _item_label(),
			Color(1.0, 0.93, 0.7), TEXT_SIZE, HORIZONTAL_ALIGNMENT_CENTER)
	if _message_left > 0.0:
		_text(Vector2(middle, bar.position.y - 20), _message,
				Color(1, 1, 1, minf(1.0, _message_left * 2.0)), TEXT_SIZE,
				HORIZONTAL_ALIGNMENT_CENTER)
	_text(Vector2(size.x - 6, 12), clock, Color.WHITE, TEXT_SIZE, HORIZONTAL_ALIGNMENT_RIGHT)
	_text(Vector2(6, 12),
			"WASD move   Left: mine   Right: place   1-%d: item   F4: fullscreen" % names.size(),
			Color(1, 1, 1, 0.7), 7)


func _item_label() -> String:
	return Catalog.ITEMS[selected].label if selected else ""


func _text(at: Vector2, text: String, color: Color, text_size: int,
		align := HORIZONTAL_ALIGNMENT_LEFT) -> void:
	var font := ThemeDB.fallback_font
	var width := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, text_size).x
	if align == HORIZONTAL_ALIGNMENT_RIGHT:
		at.x -= width
	elif align == HORIZONTAL_ALIGNMENT_CENTER:
		at.x -= width / 2.0
	draw_string_outline(font, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, text_size, 2,
			Color(0.08, 0.07, 0.11, color.a))
	draw_string(font, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, text_size, color)
