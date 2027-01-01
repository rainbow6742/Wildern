class_name TargetMarker
extends Node2D
## The frame around the cell under the mouse, with the mining progress below it.

var allowed := true
var progress := 0.0


func show_at(at: Vector2, is_allowed: bool, mining_progress: float) -> void:
	position = at
	allowed = is_allowed
	progress = mining_progress
	queue_redraw()


func _draw() -> void:
	var color := Color(1, 1, 1, 0.75) if allowed else Color(1, 0.35, 0.3, 0.45)
	draw_rect(Rect2(-8, -8, 16, 16), color, false, 1.0)
	if progress > 0.0:
		draw_rect(Rect2(-8, 10, 16, 3), Color(0.1, 0.1, 0.14, 0.9))
		draw_rect(Rect2(-7, 11, 14.0 * progress, 1), Color(1.0, 0.86, 0.4))
