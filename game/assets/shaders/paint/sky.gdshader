shader_type sky;
render_mode use_half_res_pass;
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform vec3 zenith : source_color = vec3(0.16, 0.42, 0.72);
uniform vec3 horizon : source_color = vec3(0.80, 0.88, 0.90);
uniform vec3 below : source_color = vec3(0.55, 0.62, 0.62);
uniform vec3 sun_tint : source_color = vec3(1.0, 0.90, 0.72);
uniform vec3 cloud_lit : source_color = vec3(1.0, 0.98, 0.94);
uniform vec3 cloud_dark : source_color = vec3(0.62, 0.68, 0.80);
uniform float cloudiness = 0.48;
uniform float stars = 0.0;
uniform float aurora = 0.0;
uniform float exposure = 1.0;
uniform float drift = 0.0;
uniform vec3 sun_dir = vec3(0.3, 0.6, 0.4);
uniform vec3 moon_dir = vec3(-0.4, 0.5, -0.6);
uniform float moon = 0.0;

float billow(vec2 p) {
	float a = texture(noise_tex, p * 0.042).r;
	float b = texture(noise_tex, p * 0.15 + 0.3).r;
	float c = 1.0 - texture(noise_tex, p * 0.30 + 0.7).b;
	float d = texture(noise_tex, p * 0.42 + 0.1).g;
	return a * 0.60 + b * 0.17 + c * 0.17 + d * 0.06;
}

void sky() {
	vec3 d = EYEDIR;
	float y = d.y;
	vec3 col = mix(horizon, zenith, pow(clamp(y, 0.0, 1.0), 0.55));
	float sd = max(dot(d, normalize(sun_dir)), 0.0);
	col += sun_tint * (pow(sd, 6.0) * 0.16 + pow(sd, 60.0) * 0.35) * smoothstep(-0.12, 0.05, sun_dir.y);
	if (y > 0.0) {
		if (stars > 0.0 && !AT_CUBEMAP_PASS) {
			vec3 q = d * 95.0;
			vec3 id = floor(q);
			vec3 h = fract(sin(vec3(dot(id, vec3(12.7, 31.1, 74.7)), dot(id, vec3(26.9, 18.3, 24.6)), dot(id, vec3(11.3, 27.1, 12.4)))) * 43758.5);
			float star = smoothstep(0.24 * h.z + 0.05, 0.0, length(fract(q) - 0.25 - h * 0.5)) * step(0.90, h.x);
			col += star * stars * (0.5 + 0.8 * h.y) * smoothstep(0.02, 0.25, y) * (0.75 + 0.25 * sin(TIME * 2.0 + h.y * 40.0));
			float milky = texture(noise_tex, d.xz * 0.4 + 0.2).g * smoothstep(0.45, 0.0, abs(dot(d, normalize(vec3(0.6, 0.35, -0.5)))));
			col += vec3(0.16, 0.18, 0.30) * milky * stars * 0.55;
		}
		if (aurora > 0.0) {
			vec2 p = d.xz / (y + 0.25);
			for (int i = 0; i < 9; i++) {
				float l = float(i) / 9.0;
				vec2 s = p * (1.0 + l * 0.32);
				float w = texture(noise_tex, s * 0.045 + vec2(drift * 0.11, 0.0)).r;
				float band = smoothstep(0.060, 0.0, abs(w - 0.50)) + 0.6 * smoothstep(0.045, 0.0, abs(w - 0.66));
				float ray = 0.45 + 0.9 * texture(noise_tex, vec2(s.x * 0.6 + s.y * 0.25, drift * 0.07)).g;
				vec3 tint = mix(vec3(0.10, 0.95, 0.50), vec3(0.50, 0.22, 0.90), smoothstep(0.25, 1.0, l));
				col += tint * band * ray * (1.0 - l) * 0.15 * aurora * smoothstep(0.03, 0.25, y);
			}
		}
		float md = max(dot(d, normalize(moon_dir)), 0.0);
		float disc = smoothstep(0.99925, 0.9994, md);
		float crater = texture(noise_tex, d.xy * 7.0).g;
		col += moon * (disc * vec3(1.0, 0.97, 0.88) * mix(0.75, 1.1, crater) * 1.3 + pow(md, 300.0) * 0.20 + pow(md, 24.0) * 0.05);
		col += sun_tint * smoothstep(0.99965, 0.9999, sd) * 14.0 * smoothstep(-0.03, 0.03, sun_dir.y);
		// Cumulus painted on a low dome, lit from the sun side.
		vec2 p = d.xz / (y + 0.27) * 0.66 + vec2(drift, drift * 0.35);
		float cover = mix(0.80, 0.30, cloudiness);
		float n = billow(p);
		vec2 toward = normalize(sun_dir.xz + 0.001) * 0.11;
		float n2 = billow(p + toward);
		float edge = 0.035;
		float body = smoothstep(cover, cover + edge + 0.05 * cloudiness, n);
		float thick = clamp((n - cover) * 4.5, 0.0, 1.0);
		float light = clamp(0.62 + (n - n2) * 4.2 - thick * 0.38, 0.0, 1.0);
		light = mix(light, smoothstep(0.25, 0.75, light), 0.6);
		vec3 cc = mix(cloud_dark, cloud_lit, light);
		cc += sun_tint * pow(sd, 10.0) * 0.35 * (1.0 - thick);
		float haze = smoothstep(0.015, 0.20, y);
		col = mix(col, mix(horizon, cc, haze), body * mix(0.35, 0.96, haze));
	} else {
		col = mix(horizon, below, smoothstep(0.0, -0.25, y));
	}
	COLOR = col * exposure;
}
