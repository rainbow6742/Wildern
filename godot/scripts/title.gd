class_name Title
extends Node2D
## The title screen: a new island drifts by behind the name of the game and the buttons.

const GAME := preload("res://scenes/main.tscn")
## Seconds the camera takes to go around the island once.
const ROUND_SECONDS := 150.0

var map := WorldMap.new(MapGenerator.island(randi_range(1, 999999)))
## Seconds since sunrise, so that staying here long enough shows the night too.
var time := 20.0

@onready var camera: Camera2D = $Camera
@onready var tint: CanvasModulate = $Tint
@onready var play_button: Button = $Screen/Menu/Play


func _ready() -> void:
	add_child(map)
	camera.limit_right = map.data.size.x * Catalog.TILE
	camera.limit_bottom = map.data.size.y * Catalog.TILE
	play_button.pressed.connect(_play)
	$Screen/Menu/Fullscreen.pressed.connect(func() -> void: Fullscreen.toggle(get_window()))
	$Screen/Menu/Quit.pressed.connect(func() -> void: get_tree().quit())
	for button: Button in [play_button, $Screen/Menu/Fullscreen, $Screen/Menu/Quit]:
		# Pointing and the keyboard move the same highlight, so only one button is lit.
		button.mouse_entered.connect(button.grab_focus)
	play_button.grab_focus()
	_process(0.0)


func _process(delta: float) -> void:
	time += delta
	var extent := Vector2(map.data.size * Catalog.TILE)
	camera.position = extent / 2.0 + Vector2.from_angle(time * TAU / ROUND_SECONDS) * extent / 5.0
	tint.color = Lights.sky_color(time)
	map.set_light_strength(Lights.strength(tint.color))


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("fullscreen"):
		Fullscreen.toggle(get_window())


func _play() -> void:
	get_tree().change_scene_to_packed(GAME)
