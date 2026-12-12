shader_type spatial;

// UV.x holds a part number from the Blender kit, shared by every vertex
// of the component. All rotations are in model space, including shadows.
uniform vec4 paint : source_color = vec4(0.0);
uniform float phase = 0.0;
uniform float stride = 0.0;
uniform float axle = 0.0;
uniform float braking = 0.0;
varying flat float part;

mat2 turn(float a) {
	return mat2(vec2(cos(a), sin(a)), vec2(-sin(a), cos(a)));
}

void vertex() {
	part = round(UV.x * 16.0);
	if (part == 1.0) {
		vec2 pivot = vec2(0.34, sign(VERTEX.z) * axle);
		VERTEX.yz = pivot + turn(-phase) * (VERTEX.yz - pivot);
		NORMAL.yz = turn(-phase) * NORMAL.yz;
	} else if (axle == 0.0) {
		float cycle = fract(phase + (VERTEX.x > 0.0 ? 0.5 : 0.0));
		float lift = max(0.0, -sin(cycle * TAU));
		float bob = -0.035 * pow(abs(cos(phase * TAU)), 2.0) * stride;
		if (part >= 5.0 && part <= 7.0) {
			// Constant rearward foot speed on the ground, eased swing
			// forward. Solve the knee between the hip and ankle.
			float reach = cycle < 0.5 ? cycle * 4.0 - 1.0 : cos((cycle - 0.5) * TAU);
			vec2 foot = vec2(0.15 + 0.13 * lift * stride, reach * 0.265 * stride);
			vec2 hip = vec2(0.72 + bob, 0.0);
			vec2 delta = foot - hip;
			float bend = acos(clamp(length(delta) / 0.57, 0.0, 1.0));
			float thigh = atan(-delta.y, -delta.x) + bend;
			float angle = part == 5.0 ? thigh : thigh - 2.0 * bend;
			if (part == 7.0) {
				VERTEX.yz += foot - vec2(0.15, 0.0);
			} else {
				vec2 knee = hip + turn(thigh) * vec2(-0.285, 0.0);
				vec2 joint = part == 5.0 ? hip : knee;
				float rest = part == 5.0 ? 0.72 : 0.435;
				VERTEX.yz = joint + turn(angle) * (VERTEX.yz - vec2(rest, 0.0));
				NORMAL.yz = turn(angle) * NORMAL.yz;
			}
		} else {
			if (part == 8.0) {
				mat2 swing = turn(-cos(cycle * TAU) * 0.46 * stride);
				VERTEX.yz = vec2(1.19, 0.0) + swing * (VERTEX.yz - vec2(1.19, 0.0));
				NORMAL.yz = swing * NORMAL.yz;
			}
			VERTEX.y += bob;
			VERTEX.x += 0.024 * stride * sin(phase * TAU);
		}
	}
}

void fragment() {
	ALBEDO = OUTPUT_IS_SRGB ? sqrt(COLOR.rgb) : COLOR.rgb;
	if (paint.a > 0.0 && part == 0.0 && COLOR.r > COLOR.g * 2.0) {
		ALBEDO = paint.rgb;
	}
	ROUGHNESS = axle > 0.0 ? 0.42 : 0.74;
	if (part == 2.0) {
		ROUGHNESS = 0.19;
		ALBEDO += vec3(0.05, 0.12, 0.16) * pow(1.0 - abs(dot(VIEW, NORMAL)), 2.0);
	}
	if (part == 3.0) { EMISSION = COLOR.rgb * 0.55; }
	if (part == 4.0) { EMISSION = vec3(1.0, 0.025, 0.01) * braking * 2.0; }
}
