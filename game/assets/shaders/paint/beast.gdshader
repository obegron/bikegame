shader_type spatial;
render_mode cull_disabled;
#include "cast.gdshaderinc"
// Animals. UV = (region, weight): 0 body, 1 front leg, 2 hind leg, 3 neck, 4 tail, 5 wing.
uniform float hip = 0.8;
uniform float front = 0.4;
uniform float back = 0.5;
uniform vec2 neck = vec2(1.0, 0.5);   // y and forward offset of the neck root
uniform vec2 tail = vec2(1.0, -0.6);
uniform float reach_down = 1.0;       // how far the neck folds when feeding
instance uniform float phase = 0.0;
instance uniform float stride = 0.0;
instance uniform float graze = 0.0;
instance uniform float clock = 0.0;

void vertex() {
	rest = VERTEX;
	region = round(UV.x);
	float w = UV.y;
	float side = VERTEX.x > 0.0 ? 1.0 : -1.0;
	vec3 p = VERTEX;
	vec3 n = NORMAL;
	float bob = hip * stride * 0.022 * cos(phase * TAU * 2.0);
	if (region == 1.0 || region == 2.0) {
		// Four-beat walk: each foot a quarter turn after the last.
		float cycle = fract(phase + (side > 0.0 ? 0.5 : 0.0) + (region == 2.0 ? 0.25 : 0.0));
		float swing = cycle < 0.6 ? cycle / 0.3 - 1.0 : cos((cycle - 0.6) / 0.4 * PI);
		float lift = cycle < 0.6 ? 0.0 : sin((cycle - 0.6) / 0.4 * PI);
		vec2 root = vec2(hip, region == 1.0 ? -front : back);
		float a = -swing * 0.36 * stride;
		float bend = lift * 0.95 * stride * (region == 1.0 ? 1.0 : -0.75);
		vec2 q = p.yz;
		vec2 knee = vec2(hip * 0.50, root.y);
		float ks = smoothstep(hip * 0.58, hip * 0.42, q.x);
		q = knee + turn(-bend * ks) * (q - knee);
		q = root + turn(a) * (q - root);
		p.yz = mix(p.yz + vec2(bob, 0.0), q, w);
		n.yz = mix(n.yz, turn(a - bend * ks) * n.yz, w);
	} else {
		p.y += bob;
		if (region == 3.0) {
			float chew = sin(clock * 7.0) * 0.02 * graze;
			float nod = (graze * reach_down + chew - stride * 0.05 * cos(phase * TAU * 2.0) + sin(clock * 0.7) * 0.05 * (1.0 - graze)) * w;
			float look = sin(clock * 0.31) * sin(clock * 0.17 + 1.0) * 0.55 * (1.0 - graze) * (1.0 - stride * 0.7) * w;
			vec2 root = vec2(neck.x + bob, -neck.y);
			p.yz = root + turn(nod) * (p.yz - root);
			n.yz = turn(nod) * n.yz;
			p.xz = vec2(0.0, root.y) + turn(look) * (p.xz - vec2(0.0, root.y));
			n.xz = turn(look) * n.xz;
		} else if (region == 4.0) {
			float wag = (sin(clock * 2.3) * 0.22 + sin(clock * 0.9) * 0.14) * w;
			p.xy = vec2(0.0, tail.x) + turn(wag) * (p.xy - vec2(0.0, tail.x));
			n.xy = turn(wag) * n.xy;
		} else if (region == 5.0) {
			p.x += side * max(0.0, sin(clock * 0.8) - 0.9) * 0.3 * hip;
		} else {
			p.x *= 1.0 + sin(clock * 1.6) * 0.006;
		}
	}
	VERTEX = p;
	NORMAL = normalize(n);
}

void fragment() {
	float b = brush_at(rest, 1.3);
	vec3 c = COLOR.rgb * mix(0.84, 1.12, smoothstep(0.25, 0.75, b));
	float rim = pow(1.0 - clamp(dot(VIEW, NORMAL), 0.0, 1.0), 3.0);
	ALBEDO = c * (1.0 + rim * 0.6 * step(0.4, COLOR.a)) * mix(1.0, 0.8, p_wet * step(0.5, COLOR.a));
	ROUGHNESS = mix(COLOR.a, COLOR.a * 0.6, p_wet);
	BACKLIGHT = c * 0.10;
}
