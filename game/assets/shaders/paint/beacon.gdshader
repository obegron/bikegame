shader_type spatial;
render_mode unshaded, cull_disabled, blend_add, shadows_disabled, depth_draw_never, fog_disabled;
uniform vec3 tint : source_color = vec3(1.0, 0.78, 0.35);
void fragment() {
	float h = clamp(UV.y * 2.0, 0.0, 1.0);
	float rim = pow(1.0 - abs(dot(normalize(NORMAL), VIEW)), 1.6);
	ALBEDO = tint;
	ALPHA = pow(h, 5.0) * (0.12 + 0.42 * rim) * (0.85 + 0.15 * sin(TIME * 2.5));
}
