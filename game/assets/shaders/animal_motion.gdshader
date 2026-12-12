shader_type spatial;

// Model-space shoulder height, half axle spacing and tail attachment (y,z).
uniform vec4 anatomy;
uniform float phase;
uniform float stride;
uniform float clock;
uniform bool goose;
uniform bool long_tail;

mat2 bend(float a) {
	return mat2(vec2(cos(a), sin(a)), vec2(-sin(a), cos(a)));
}

void vertex() {
	int part = int(round(UV.x * 16.0));
	float side = sign(VERTEX.x);
	float hip = anatomy.x;
	float bob = hip * stride * 0.036 * (1.0 - cos(2.0 * phase));
	if (part == 1 || part == 2) {
		// Diagonal pairs alternate. Only lift the foot on its forward stroke.
		float pair = part == 1 ? -1.0 : 1.0;
		float step_dir = side * pair;
		float reach = step_dir * sin(phase) * stride;
		float lift = max(0.0, -step_dir * cos(phase)) * stride;
		vec2 pivot = vec2(hip, pair * anatomy.y);
		mat2 leg = bend(-reach * 0.49);
		VERTEX.yz = pivot + leg * (VERTEX.yz - pivot);
		NORMAL.yz = leg * NORMAL.yz;
		VERTEX.y += lift * hip * 0.19;
	} else {
		VERTEX.y += bob;
		if (part == 3) {
			float idle = smoothstep(0.12, 0.88, sin(clock * 1.65)) * (1.0 - stride);
			float nod = sin(phase * 2.0) * stride * 0.06 - idle * (goose ? 0.58 : 0.32);
			vec2 joint = vec2(hip + bob, -anatomy.y);
			VERTEX.yz = joint + bend(nod) * (VERTEX.yz - joint);
			NORMAL.yz = bend(nod) * NORMAL.yz;
		} else if (part == 4) {
			mat2 wag = bend(sin(clock * (long_tail ? 2.5 : 6.0)) * (0.23 + stride * 0.19));
			if (long_tail) {
				VERTEX.xy = vec2(0.0, anatomy.z) + wag * (VERTEX.xy - vec2(0.0, anatomy.z));
				NORMAL.xy = wag * NORMAL.xy;
			} else {
				VERTEX.xz = vec2(0.0, anatomy.w) + wag * (VERTEX.xz - vec2(0.0, anatomy.w));
				NORMAL.xz = wag * NORMAL.xz;
			}
		} else if (part == 5) {
			vec2 hinge = vec2(side * 0.2, 0.59);
			mat2 wing = bend(side * (0.12 + 0.24 * stride * sin(phase)));
			VERTEX.xy = hinge + wing * (VERTEX.xy - hinge);
			NORMAL.xy = wing * NORMAL.xy;
		}
	}
}

void fragment() {
	ALBEDO = OUTPUT_IS_SRGB ? sqrt(COLOR.rgb) : COLOR.rgb;
	ROUGHNESS = 0.78;
}
