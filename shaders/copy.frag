#version 330 core

// Final post-stack blit: copy the processed frame to the target framebuffer.
// The viewport sets the output size, so this is also the display upscale.
// u_desaturate (0-1) drains colour toward luminance: the held frame under the pause screen.
uniform sampler2D u_texture;
uniform float u_desaturate;

in vec2 v_uv;
out vec4 f_color;

void main() {
    vec3 rgb = texture(u_texture, v_uv).rgb;
    float luma = dot(rgb, vec3(0.2126, 0.7152, 0.0722));
    f_color = vec4(mix(rgb, vec3(luma), u_desaturate), 1.0);
}
