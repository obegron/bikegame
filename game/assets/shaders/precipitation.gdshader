shader_type particles;
render_mode disable_force, disable_velocity;
uniform bool snow;

// Stable seeds per slot keep the field continuous even as particle lifetimes loop.
vec3 seed_for(float index) {
	vec3 seed = fract(index * vec3(0.1031, 0.1030, 0.0973));
	seed += dot(seed, seed.yxz + 33.33);
	return fract((seed.xxy + seed.yzz) * seed.zyx);
}

void start() {
	CUSTOM.xyz = seed_for(float(INDEX) + 1.0);
	CUSTOM.w = seed_for(float(INDEX) + 311.0).x;
}

void process() {
	// Wrap in world space so turning or accelerating never drags the flakes.
	vec3 volume = vec3(36.0, 16.0, 36.0);
	vec3 center = EMISSION_TRANSFORM[3].xyz;
	float speed = CUSTOM.w;
	vec3 velocity = snow ? vec3(0.6, -mix(1.05, 2.45, speed), 0.25)
	                     : vec3(2.5, -mix(14.0, 21.0, speed), 0.85);
	vec3 field = CUSTOM.xyz * volume + velocity * TIME;
	if (snow) {
		float phase = CUSTOM.y * TAU + TIME * (0.75 + speed);
		field.xz += vec2(sin(phase), cos(phase * 1.31)) * 0.54;
		field.x += 0.48 * sin(TIME * 0.83 + field.z * 0.12);
	}
	TRANSFORM[3].xyz = center + mod(field - center + volume * 0.5, volume) - volume * 0.5;
}
