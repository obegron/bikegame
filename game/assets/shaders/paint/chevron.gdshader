shader_type spatial;
render_mode unshaded, fog_disabled, cull_disabled, shadows_disabled;
uniform vec3 tint : source_color = vec3(1.0, 0.78, 0.35);
varying float a;
void vertex() { a = COLOR.a; }
void fragment() {
	ALBEDO = tint * 1.25;
	ALPHA = a * (0.82 + 0.16 * sin(TIME * 3.0));
}
