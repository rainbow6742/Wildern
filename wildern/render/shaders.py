"""The programs that run on the graphics card (GLSL)."""

_FOG = """
uniform vec3 fog_color;
uniform vec2 fog_range;  // where fog starts and where it hides everything, in blocks

vec3 with_fog(vec3 color, float distance_to_eye) {
    return mix(color, fog_color, smoothstep(fog_range.x, fog_range.y, distance_to_eye));
}
"""

BLOCK_VERTEX = """
#version 330
uniform mat4 view_projection;
uniform vec3 eye;
in vec3 in_position;
in vec2 in_uv;
in float in_layer;
in float in_shade;
in float in_flow;
out vec2 uv;
out float eye_distance;
flat out float layer;
flat out float shade;
flat out float flow;

void main() {
    gl_Position = view_projection * vec4(in_position, 1.0);
    eye_distance = distance(in_position, eye);
    uv = in_uv;
    layer = in_layer;
    shade = in_shade;
    flow = in_flow;
}
"""

BLOCK_FRAGMENT = """
#version 330
uniform sampler2DArray textures;
uniform vec3 light;
uniform float time;
uniform float opacity;
in vec2 uv;
in float eye_distance;
flat in float layer;
flat in float shade;
flat in float flow;
out vec4 color;
""" + _FOG + """
void main() {
    // Fluids move in steps of whole texture pixels.
    vec2 moved = uv - vec2(0.0, floor(time * flow * 16.0) / 16.0);
    vec4 texel = texture(textures, vec3(moved, layer));
    if (texel.a < 0.5) discard;
    vec3 lit = shade > 1.0 ? texel.rgb : texel.rgb * shade * light;
    color = vec4(with_fog(lit, eye_distance), opacity);
}
"""

BOX_VERTEX = """
#version 330
uniform mat4 view_projection;
uniform vec3 eye;
// One corner of a 1x1x1 box, and how light its side is
in vec3 in_corner;
in float in_shade;
// Per box, see wildern/render/boxes.py
in vec4 in_origin_yaw;
in vec4 in_pivot_swing;
in vec3 in_center;
in vec3 in_size;
in vec3 in_color;
in vec3 in_style;
out vec3 surface;
out float eye_distance;
flat out vec3 box_color;
flat out float shade;
flat out vec3 style;

void main() {
    vec3 p = in_center + in_corner * in_size - in_pivot_swing.xyz;
    float c = cos(in_pivot_swing.w), s = sin(in_pivot_swing.w);
    p = vec3(p.x * c - p.y * s, p.x * s + p.y * c, p.z) + in_pivot_swing.xyz;
    c = cos(in_origin_yaw.w);
    s = sin(in_origin_yaw.w);
    p = vec3(p.x * c - p.z * s, p.y, p.x * s + p.z * c) + in_origin_yaw.xyz;
    gl_Position = view_projection * vec4(p, 1.0);
    eye_distance = distance(p, eye);
    surface = in_corner * in_size;
    box_color = in_color;
    shade = in_shade;
    style = in_style;
}
"""

BOX_FRAGMENT = """
#version 330
uniform vec3 light;
in vec3 surface;
in float eye_distance;
flat in vec3 box_color;
flat in float shade;
flat in vec3 style;  // grain, lit, fogged
out vec4 color;
""" + _FOG + """
void main() {
    // Uneven pixels of 1/16 block, like on the block textures
    vec3 pixel = floor(surface * 16.0 + 0.01);
    float noise = fract(sin(dot(pixel, vec3(12.9898, 78.233, 37.719))) * 43758.5453);
    vec3 painted = box_color * (1.0 + style.x * (noise - 0.5) * 0.18);
    vec3 lit = style.y > 0.5 ? painted * shade * light : painted;
    color = vec4(style.z > 0.5 ? with_fog(lit, eye_distance) : lit, 1.0);
}
"""
