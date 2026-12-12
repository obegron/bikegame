shader_type spatial;
uniform vec4 base_color : source_color;
uniform float roughness = 0.68;
varying vec3 local;
varying vec3 face;

void vertex() {
	local = VERTEX;
	face = NORMAL;
}

void fragment() {
	// The rounded box generator swaps UV axes on the end walls.
	vec2 wall = abs(face.x) > abs(face.z) ? UV.yx : UV;
	float height = wall.y;
	float border = min(wall.x, 1.0-wall.x);
	float aa = max(fwidth(border),0.0001);
	float corner = 0.035 + 0.017 * mod(floor(local.y * 2.0),2.0);
	float quoins = 1.0 - smoothstep(corner-aa,corner+aa,border);
	float eaves = smoothstep(0.89,1.0,height);
	float plinth = 1.0 - smoothstep(0.048,0.055,height);
	float detail = 1.0 - smoothstep(0.4,1.0,abs(face.y));
	vec3 wall_color = base_color.rgb * (0.9 + 0.1 * height);
	wall_color = mix(wall_color,vec3(0.94,0.82,0.63),0.54*quoins);
	wall_color *= 1.0 - 0.23 * eaves - 0.26 * plinth;
	ALBEDO = mix(base_color.rgb,wall_color,detail);
	ROUGHNESS = roughness;
}
