shader_type spatial;
uniform vec4 base_color : source_color;
uniform float roughness = 0.76;
varying vec3 local;
varying vec3 face;

void vertex() {
	local = VERTEX;
	face = NORMAL;
}

void fragment() {
	vec2 cell = vec2(abs(face.x) > abs(face.z) ? local.z : local.x, local.y) / vec2(0.83,0.39);
	float width = max(fwidth(cell.x), fwidth(cell.y));
	cell.x += fract(floor(cell.y) * 0.617);
	float tint = fract(dot(floor(cell), vec2(0.377,0.761)));
	float mortar = 1.0 - smoothstep(0.015,0.07+width,min(fract(cell.x),fract(cell.y)));
	float fade = (1.0 - smoothstep(0.15,0.6,width)) * (1.0 - abs(face.y));
	ALBEDO = base_color.rgb * mix(1.0,0.86 + tint*0.22 - mortar*0.24,fade);
	ROUGHNESS = roughness;
}
