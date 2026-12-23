shader_type spatial;
render_mode cull_disabled;
#include "cast.gdshaderinc"
// One skeleton for the whole cast. UV = (region, weight): 0 body, 1 leg, 2 arm, 3 head, 4 skirt.
const float HIP = 0.90;
const float KNEE = 0.49;
const float ANKLE = 0.085;
instance uniform float phase = 0.0;
instance uniform float stride = 0.0;
instance uniform float wave = 0.0;
instance uniform float gaze = 0.0;
instance uniform float breath = 0.0;

float reach_at(float cycle) {
	return cycle < 0.5 ? cycle * 4.0 - 1.0 : cos((cycle - 0.5) * TAU);
}

// Cloth over the legs: the front panel is pushed ahead by the leading leg, the back trails.
float drape(vec3 p, float top) {
	float across = smoothstep(-0.10, 0.10, p.x);
	float r = mix(reach_at(fract(phase)), reach_at(fract(phase + 0.5)), across);
	float down = clamp((top - p.y) / (top - ANKLE), 0.0, 1.0);
	float ahead = smoothstep(0.06, -0.06, p.z);
	float knee = -0.13 * sin(min(down * 1.9, 1.0) * PI * 0.5) * smoothstep(0.5, -0.6, r);
	return mix(max(r, 0.0) * 0.27 * down, min(r, 0.0) * 0.24 * down + knee * step(0.001, down), ahead);
}

void vertex() {
	rest = VERTEX;
	region = round(UV.x);
	float w = UV.y;
	float side = VERTEX.x > 0.0 ? 1.0 : -1.0;
	float cycle = fract(phase + (side > 0.0 ? 0.5 : 0.0));
	// Forward is -Z: the planted foot slides back at constant speed, the other swings ahead.
	float reach = cycle < 0.5 ? cycle * 4.0 - 1.0 : cos((cycle - 0.5) * TAU);
	float bob = -0.030 * pow(abs(cos(phase * TAU)), 2.0) * stride;
	vec3 p = VERTEX;
	vec3 n = NORMAL;
	if (region == 1.0) {
		float lift = max(0.0, -sin(cycle * TAU));
		vec2 hip = vec2(HIP + bob, 0.0);
		vec2 foot = vec2(ANKLE + 0.12 * lift * stride, reach * 0.29 * stride);
		vec2 d = foot - hip;
		float l1 = HIP - KNEE;
		float l2 = KNEE - ANKLE;
		float len = min(length(d), l1 + l2 - 0.001);
		float bend = acos(clamp((l1 * l1 + len * len - l2 * l2) / (2.0 * l1 * len), -1.0, 1.0));
		float line = atan(-d.y, -d.x);
		float a1 = line + bend;
		vec2 knee = hip + turn(a1) * vec2(-l1, 0.0);
		vec2 e = foot - knee;
		float a2 = atan(-e.y, -e.x);
		float roll = (cycle > 0.5 ? -0.55 * lift : 0.0) * stride - 0.25 * max(0.0, reach) * stride * step(cycle, 0.5);
		vec2 q = p.yz;
		vec2 thigh = hip + turn(a1) * (q - vec2(HIP, 0.0));
		vec2 shin = knee + turn(a2) * (q - vec2(KNEE, 0.0));
		vec2 sole = foot + turn(roll) * (q - vec2(ANKLE, 0.0));
		float ks = smoothstep(KNEE + 0.07, KNEE - 0.07, q.x);
		float fs = smoothstep(ANKLE + 0.06, ANKLE + 0.01, q.x);
		vec2 posed = mix(mix(thigh, shin, ks), sole, fs);
		vec2 nq = mix(mix(turn(a1) * n.yz, turn(a2) * n.yz, ks), turn(roll) * n.yz, fs);
		p.yz = mix(q + vec2(bob, 0.0), posed, w);
		n.yz = mix(n.yz, nq, w);
	} else {
		if (region == 2.0) {
			vec2 shoulder = vec2(1.365, 0.0);
			vec2 elbow = vec2(1.115, 0.01);
			float swing = -reach * 0.42 * stride;
			float fold = -(0.10 + 0.30 * stride + 0.10 * max(0.0, -swing) * 3.0);
			float s1 = side > 0.0 ? wave : 0.0;
			float es = smoothstep(1.16, 1.07, p.y);
			vec3 a = p;
			a.yz = elbow + turn(-fold * es) * (a.yz - elbow);
			a.yz = shoulder + turn(-swing) * (a.yz - shoulder);
			vec3 an = n;
			an.yz = turn(-swing - fold * es) * an.yz;
			if (s1 > 0.0) {
				// Lift the right arm sideways and wag the forearm.
				vec2 sh = vec2(side * 0.185, 1.365);
				vec2 el = vec2(side * 0.215, 1.115);
				vec3 b = p;
				float wag = 1.05 + 0.32 * sin(TIME * 9.0);
				b.xy = el + turn(wag * s1 * es) * (b.xy - el);
				b.xy = sh + turn(1.45 * s1) * (b.xy - sh);
				a = mix(a, b, smoothstep(0.0, 0.3, s1));
				an.xy = mix(an.xy, turn((1.45 + wag * es) * s1) * n.xy, s1);
			}
			// Coat tails and robes follow the legs beneath them.
			p.z += drape(p, HIP + 0.06) * (1.0 - w) * stride;
			p = mix(p, a, w);
			n = mix(n, an, w);
			p.z -= (1.0 - w) * smoothstep(1.05, 1.25, p.y) * smoothstep(0.0, -0.1, p.z) * sin(TIME * 1.9 + breath) * 0.004;
		} else if (region == 3.0) {
			float g = gaze * w;
			p.xz = turn(-g) * p.xz;
			n.xz = turn(-g) * n.xz;
			p.y += sin(TIME * 1.9 + breath) * 0.0015;
		} else if (region == 4.0) {
			p.z += drape(p, HIP + 0.02) * stride + sin(TIME * 2.1 + p.x * 9.0 + breath) * 0.010 * w;
		}
		p.y += bob;
		p.x += 0.018 * stride * sin(phase * TAU);
	}
	VERTEX = p;
	NORMAL = normalize(n);
}

void fragment() {
	float b = brush_at(rest, 1.9);
	float rough = COLOR.a;
	vec3 c = COLOR.rgb * mix(0.88, 1.10, smoothstep(0.25, 0.75, b));
	float rim = pow(1.0 - clamp(dot(VIEW, NORMAL), 0.0, 1.0), 3.0);
	ALBEDO = c * (1.0 + rim * 0.55 * step(0.45, rough)) * mix(1.0, 0.82, p_wet * step(0.7, rough));
	ROUGHNESS = mix(rough, rough * 0.6, p_wet);
	SPECULAR = rough > 0.45 && rough < 0.6 ? 0.35 : 0.5;
	// Skin and cloth pass a little light through at the edges.
	BACKLIGHT = c * vec3(0.20, 0.10, 0.07);
}
