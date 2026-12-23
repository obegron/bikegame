shader_type spatial;
render_mode cull_disabled;
#include "cast.gdshaderinc"
// Vehicles. UV.x: 0 paint, 1 wheel, 2 glass, 3 headlight, 4 tail light, 5 fixed colour, 6 sign.
uniform float front = 1.0;
uniform float back = 1.0;
uniform float radius = 0.3;
instance uniform vec4 paint : source_color = vec4(1.0);
instance uniform float phase = 0.0;
instance uniform float steer = 0.0;
instance uniform float braking = 0.0;
instance uniform float sway = 0.0;
varying vec3 up_local;

void vertex() {
	rest = VERTEX;
	region = round(UV.x);
	vec3 p = VERTEX;
	vec3 n = NORMAL;
	if (region == 1.0) {
		bool lead = p.z < 0.0;
		vec2 hub = vec2(radius, lead ? -front : back);
		p.yz = hub + turn(-phase) * (p.yz - hub);
		n.yz = turn(-phase) * n.yz;
		if (lead) {
			vec2 pin = vec2(sign(p.x) * step(0.2, abs(p.x)) * (abs(p.x) > 0.2 ? 0.62 : 0.0), hub.y);
			p.xz = pin + turn(-steer) * (p.xz - pin);
			n.xz = turn(-steer) * n.xz;
		}
	} else {
		// Bodies lean and dip on their springs.
		p.x += sway * 0.05 * p.y;
		p.y += braking * 0.020 * -sign(p.z) * min(abs(p.z), 1.0) * -1.0 * 0.6;
	}
	up_local = n;
	VERTEX = p;
	NORMAL = n;
}

void fragment() {
	float b = brush_at(rest, 0.55);
	vec3 c = COLOR.rgb * mix(0.90, 1.08, smoothstep(0.25, 0.75, b));
	float rough = COLOR.a;
	METALLIC = 0.0;
	float rim = pow(1.0 - clamp(dot(VIEW, NORMAL), 0.0, 1.0), 3.0);
	if (region == 0.0) {
		c *= paint.rgb;
		c *= mix(0.80, 1.0, smoothstep(0.25, 0.70, rest.y));   // road dust
		CLEARCOAT = 0.7;
		CLEARCOAT_ROUGHNESS = 0.12;
	} else if (region == 2.0) {
		c = mix(vec3(0.030, 0.050, 0.062), vec3(0.16, 0.22, 0.25), smoothstep(-0.1, 0.9, up_local.y) + rim * 0.5);
		c += 0.05 * smoothstep(0.03, 0.0, abs(fract(rest.y * 0.9 + rest.z * 0.55) - 0.5) - 0.10);
		EMISSION = vec3(1.0, 0.66, 0.34) * p_night * 0.10;
		SPECULAR = 0.8;
	} else if (region == 3.0) {
		EMISSION = COLOR.rgb * mix(0.25, 4.0, p_night);
	} else if (region == 4.0) {
		EMISSION = vec3(1.0, 0.04, 0.015) * (braking * 2.2 + p_night * 0.9);
	} else if (region == 6.0) {
		EMISSION = COLOR.rgb * mix(0.25, 2.2, p_night);
	} else if (region == 5.0 && rough < 0.32 && min(c.r, min(c.g, c.b)) > 0.45) {
		METALLIC = 0.75;
	}
	ALBEDO = c * (1.0 + rim * 0.25);
	ROUGHNESS = mix(rough, rough * 0.5, p_wet);
}
