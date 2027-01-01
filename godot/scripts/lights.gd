class_name Lights
## Soft round lights, and the colour of the daylight.

const DAY_SECONDS := 240.0
const CYCLE_SECONDS := 480.0
const CAVE_COLOR := Color(0.2, 0.2, 0.3)

const _TEXTURE_SIZE := 128

static var _texture: GradientTexture2D


static func make(color: Color, radius: float) -> PointLight2D:
	if not _texture:
		_texture = _make_texture()
	var light := PointLight2D.new()
	light.texture = _texture
	light.texture_scale = radius * 2.0 / _TEXTURE_SIZE
	light.color = color
	return light


## How strongly lights show under a tint: not at all in full daylight.
static func strength(tint: Color) -> float:
	return clampf((1.0 - tint.get_luminance()) * 1.6, 0.0, 1.0)


## What everything outdoors is tinted with; time runs from sunrise, in seconds.
static func sky_color(time: float) -> Color:
	var t := fposmod(time, CYCLE_SECONDS)
	var night := Color(0.26, 0.3, 0.52)
	var dusk := Color(1.0, 0.72, 0.55)
	var stops := [[0.0, dusk], [20.0, Color.WHITE], [DAY_SECONDS - 40.0, Color.WHITE],
		[DAY_SECONDS, dusk], [DAY_SECONDS + 25.0, night], [CYCLE_SECONDS - 25.0, night],
		[CYCLE_SECONDS, dusk]]
	for i in range(1, stops.size()):
		if t <= stops[i][0]:
			var start: float = stops[i - 1][0]
			return stops[i - 1][1].lerp(stops[i][1], (t - start) / (stops[i][0] - start))
	return dusk


static func _make_texture() -> GradientTexture2D:
	var fade := Gradient.new()
	fade.set_color(0, Color.WHITE)
	fade.set_color(1, Color.BLACK)
	var texture := GradientTexture2D.new()
	texture.gradient = fade
	texture.width = _TEXTURE_SIZE
	texture.height = _TEXTURE_SIZE
	texture.fill = GradientTexture2D.FILL_RADIAL
	texture.fill_from = Vector2(0.5, 0.5)
	texture.fill_to = Vector2(1.0, 0.5)
	return texture
