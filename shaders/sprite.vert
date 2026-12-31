#version 330 core

// Per-vertex: 2D screen-space position, atlas UV, RGBA tint, flash (rgb + amount)
in vec2 a_pos;
in vec2 a_uv;
in vec4 a_tint;
in vec4 a_flash;

// Screen size in pixels — used to convert to NDC
uniform vec2 u_resolution;
uniform vec2 u_view;   // room turn about the screen centre: (cos, sin); (1, 0) = level

out vec2 v_uv;
out vec4 v_tint;
out vec4 v_flash;

vec2 turn_room(vec2 p) {
    vec2 d = p - u_resolution * 0.5;
    return u_resolution * 0.5 + vec2(d.x * u_view.x - d.y * u_view.y, d.x * u_view.y + d.y * u_view.x);
}

void main() {
    // Screen-space pixel coords (Y down) → NDC (Y up)
    vec2 ndc = turn_room(a_pos) / u_resolution * 2.0 - 1.0;
    gl_Position = vec4(ndc.x, -ndc.y, 0.0, 1.0);
    v_uv = a_uv;
    v_tint = a_tint;
    v_flash = a_flash;
}
