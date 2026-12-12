shader_type spatial;
render_mode cull_disabled;

void vertex() {
	float reach = length(VERTEX.xz);
	float phase = dot(MODEL_MATRIX[3].xz, vec2(0.14, 0.07)) + dot(VERTEX.xz, vec2(0.6, 0.4));
	VERTEX.y += reach * reach * 0.009 * sin(TIME * 1.36 + phase);
}

void fragment() {
	ALBEDO = OUTPUT_IS_SRGB ? COLOR.rgb : pow(COLOR.rgb, vec3(2.2));
	ROUGHNESS = 0.78;
}
