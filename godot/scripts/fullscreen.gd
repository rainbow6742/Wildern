class_name Fullscreen
## Switches between window and fullscreen, for every scene that listens to F4.


static func toggle(window: Window) -> void:
	window.mode = (Window.MODE_WINDOWED if window.mode == Window.MODE_FULLSCREEN
			else Window.MODE_FULLSCREEN)
