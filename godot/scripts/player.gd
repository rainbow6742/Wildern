class_name Player
extends CharacterBody2D
## Walks with WASD in eight directions. The origin is at the feet, which is what
## decides whether the player is drawn in front of or behind things.

const SPEED := 84.0
const FRAME := Vector2i(32, 32)
## Rows of player.png.
const VIEWS := ["down", "up", "side"]
## Columns of player.png: first column, number of frames, frames per second.
const MOTIONS := {"idle": [0, 2, 1.6], "walk": [2, 4, 8.0], "use": [6, 3, 9.0]}

## Brightness of the faint glow around the player in the dark.
const GLOW_ENERGY := 0.45

var facing := Vector2i.DOWN
## Set while the player works on a block; they stand still and swing the tool.
var using := false
var controls_enabled := true

var _glow := _make_glow()

@onready var sprite: AnimatedSprite2D = $Sprite


func _ready() -> void:
	sprite.sprite_frames = _make_frames()
	add_child(_glow)
	_animate()


func _physics_process(_delta: float) -> void:
	var direction := Vector2.ZERO
	if controls_enabled and not using:
		direction = Input.get_vector("move_left", "move_right", "move_up", "move_down")
	velocity = direction * SPEED
	if direction != Vector2.ZERO:
		_face_along(direction)
	move_and_slide()
	_animate()


func face_towards(point: Vector2) -> void:
	var away := point - global_position
	if absf(away.x) > absf(away.y):
		facing = Vector2i(int(signf(away.x)), 0)
	elif away.y != 0.0:
		facing = Vector2i(0, int(signf(away.y)))


func set_light_strength(strength: float) -> void:
	_glow.energy = GLOW_ENERGY * strength


## The ground the feet cover; nothing can be placed there.
func footprint() -> Rect2:
	var radius: float = $Feet.shape.radius
	return Rect2(global_position + $Feet.position - Vector2.ONE * radius,
			Vector2.ONE * radius * 2.0)


func _face_along(direction: Vector2) -> void:
	# On a diagonal, keep the current way of facing while it is still part of the movement.
	if Vector2(facing).dot(direction) > 0.3:
		return
	if absf(direction.x) >= absf(direction.y):
		facing = Vector2i(int(signf(direction.x)), 0)
	else:
		facing = Vector2i(0, int(signf(direction.y)))


func _animate() -> void:
	var view := "side" if facing.x != 0 else "up" if facing.y < 0 else "down"
	# Walking against a wall should not look like walking.
	var motion := "use" if using else "walk" if get_real_velocity().length() > 8.0 else "idle"
	sprite.flip_h = facing.x < 0
	sprite.play("%s_%s" % [motion, view])


static func _make_frames() -> SpriteFrames:
	var frames := SpriteFrames.new()
	var sheet := Tiles.sheet("player")
	for motion: String in MOTIONS:
		for row in VIEWS.size():
			var animation := "%s_%s" % [motion, VIEWS[row]]
			frames.add_animation(animation)
			frames.set_animation_speed(animation, MOTIONS[motion][2])
			for n: int in MOTIONS[motion][1]:
				var picture := AtlasTexture.new()
				picture.atlas = sheet
				picture.region = Rect2(Vector2(MOTIONS[motion][0] + n, row) * Vector2(FRAME),
						FRAME)
				frames.add_frame(animation, picture)
	return frames


## A faint glow, so that a cave is never completely black around the player.
static func _make_glow() -> PointLight2D:
	var glow := Lights.make(Color(0.8, 0.8, 1.0), 64.0)
	glow.name = "Glow"
	glow.position = Vector2(0, -8)
	return glow
