// Rain and snow cover are shared by the sky-facing surfaces on the active island.
global uniform vec2 precipitation;
global uniform vec4 tunnel_axis;

float exposure_at(vec2 point) {
	vec2 axis = tunnel_axis.zw - tunnel_axis.xy;
	float span = length(axis);
	if (span < 0.01) { return 1.0; }
	vec2 along = axis / span;
	vec2 relative = point - tunnel_axis.xy;
	float end = abs(dot(relative, along) - span * 0.5) - span * 0.5;
	float side = abs(dot(relative, vec2(-along.y, along.x))) - 10.0;
	return smoothstep(-0.2, 0.65, max(end, side));
}
