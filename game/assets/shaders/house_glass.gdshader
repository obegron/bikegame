shader_type spatial;

uniform bool framed = false;
uniform bool entrance = false;
varying vec3 local;
varying vec3 face;
varying float variant;

void vertex() {
	local = VERTEX;
	face = NORMAL;
	variant = fract(dot(MODEL_MATRIX[3].xz, vec2(0.315, 0.673)));
}

void fragment() {
	vec2 p = local.xy;
	if (framed && abs(face.x) > abs(face.z)) {
		p.x = local.z;
	}
	if (!framed) {
		p /= entrance ? vec2(1.15, 2.2) : vec2(0.95, 1.15);
	}
	vec2 edge = abs(p);
	float aa = max(fwidth(p.x), fwidth(p.y)) + 0.001;
	vec3 trim = vec3(0.83, 0.74, 0.55);
	vec3 pane = mix(vec3(0.022,0.062,0.086), vec3(0.15,0.36,0.43), p.y + 0.5);
	// A curtain on either side of some panes, below the reflected sky.
	float curtain = smoothstep(0.28 + variant * 0.25, 0.36 + variant * 0.25, edge.x + p.y * 0.12);
	pane = mix(pane, trim, curtain * 0.52);
	pane += vec3(0.07,0.11,0.12) * (1.0 - smoothstep(0.04,0.055+aa,abs(p.x-p.y*0.52+0.19)));
	if (entrance) {
		vec3 paint = mix(vec3(0.025,0.14,0.14),vec3(0.28,0.058,0.032),step(0.5,variant));
		vec2 panel = abs(vec2(edge.x - 0.203, p.y + 0.104));
		float bevel = max(panel.x / 0.15, panel.y / 0.29);
		paint *= 1.0 - 0.36 * (1.0 - smoothstep(0.02,0.05+aa,abs(bevel-1.0)));
		pane = mix(paint, pane, step(0.23,p.y) * step(edge.x,0.39) * step(p.y,0.426));
		float knob = length((p - vec2(0.375,-0.05)) * vec2(1.0,2.0));
		pane = mix(pane, vec3(1.0,0.62,0.14), 1.0 - smoothstep(0.04,0.05+aa,knob));
	}
	if (framed) {
		float frame = smoothstep(0.405-aa,0.42+aa,max(edge.x,edge.y));
		if (!entrance) {
			frame = max(frame,1.0-smoothstep(0.012,0.025+aa,min(edge.x,edge.y)));
		}
		pane = mix(pane,trim,frame);
	}
	ALBEDO = OUTPUT_IS_SRGB ? sqrt(pane) : pane;
	SPECULAR = 0.16;
	ROUGHNESS = entrance ? 0.52 : 0.39;
}
