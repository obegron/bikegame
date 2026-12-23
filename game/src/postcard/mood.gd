extends Node3D
class_name PostcardMood
## Sun, sky, haze, lamps and weather for one postcard, driven by the world clock.

const PAINT := "res://assets/paint/"
## Looks keyed by sun elevation: [elevation, zenith, horizon, light colour, light energy, ambient, exposure]
const KEYS := [
	[-18.0, "0a1430", "22355f", "86a8f0", 0.22, 0.50, 1.25],
	[-7.0, "16265a", "5b6ba0", "8fa8e8", 0.16, 0.62, 1.20],
	[-1.0, "33508f", "f09a78", "ff9a5c", 0.10, 0.72, 1.12],
	[6.0, "3a70c0", "ffc58a", "ffa858", 1.15, 0.95, 1.04],
	[18.0, "2470c8", "ffe0b8", "ffcf94", 1.60, 1.05, 1.0],
	[38.0, "1a66c4", "cfe6f0", "fff0d4", 1.80, 1.15, 1.0],
]

const LAMP := Color("ffbf78")

var clock: Node
var world: PostcardWorld
var focus: Node3D
var night := 0.0
var sun := DirectionalLight3D.new()
var environment := Environment.new()
var quality := 2

var _sky := ShaderMaterial.new()
var _lamps: Array[OmniLight3D] = []
var _lamp_timer := 0.0
var _weather: GPUParticles3D
var _drift := 0.0
var _beam: SpotLight3D


func setup(level: PostcardWorld, world_clock: Node, camera_focus: Node3D) -> void:
	world = level
	clock = world_clock
	focus = camera_focus
	var theme := world.theme
	_sky.shader = load("res://assets/shaders/paint/sky.gdshader")
	_sky.set_shader_parameter("noise_tex", load(PAINT + "noise.png"))
	_sky.set_shader_parameter("cloudiness", float(theme.clouds))
	var sky := Sky.new()
	sky.sky_material = _sky
	sky.process_mode = Sky.PROCESS_MODE_REALTIME
	sky.radiance_size = Sky.RADIANCE_SIZE_256
	environment.background_mode = Environment.BG_SKY
	environment.sky = sky
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	environment.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	environment.tonemap_mode = Environment.TONE_MAPPER_AGX
	environment.tonemap_white = 6.0
	environment.adjustment_enabled = true
	environment.adjustment_contrast = 1.12
	environment.adjustment_saturation = 1.30
	environment.ssao_enabled = true
	environment.ssao_radius = 1.6
	environment.ssao_intensity = 1.8
	environment.ssao_power = 1.4
	environment.glow_enabled = true
	environment.glow_intensity = 0.55
	environment.glow_bloom = 0.04
	environment.glow_hdr_threshold = 1.05
	environment.glow_blend_mode = Environment.GLOW_BLEND_MODE_SOFTLIGHT
	environment.fog_enabled = true
	environment.fog_mode = Environment.FOG_MODE_EXPONENTIAL
	environment.fog_sky_affect = 0.0
	environment.volumetric_fog_length = 110.0
	environment.volumetric_fog_anisotropy = 0.65
	environment.volumetric_fog_sky_affect = 0.0
	environment.ssr_max_steps = 72
	environment.ssr_fade_out = 1.6
	var holder := WorldEnvironment.new()
	holder.environment = environment
	add_child(holder)
	sun.shadow_enabled = true
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	sun.directional_shadow_max_distance = 190.0
	sun.directional_shadow_split_1 = 0.06
	sun.directional_shadow_split_2 = 0.18
	sun.directional_shadow_split_3 = 0.45
	sun.directional_shadow_blend_splits = true
	sun.shadow_bias = 0.05
	sun.shadow_normal_bias = 1.4
	sun.shadow_blur = 1.3
	sun.light_angular_distance = 0.6
	add_child(sun)
	for i in 16:
		var lamp := OmniLight3D.new()
		lamp.omni_range = 13.0
		lamp.omni_attenuation = 1.3
		lamp.light_color = Color("ffbf78")
		lamp.shadow_enabled = i < 3
		lamp.shadow_bias = 0.08
		lamp.distance_fade_enabled = true
		lamp.distance_fade_begin = 60.0
		lamp.visible = false
		add_child(lamp)
		_lamps.append(lamp)
	for mark: Array in world.data.landmarks:
		if String(mark[0]) == "nordlys/lighthouse":
			_beam = SpotLight3D.new()
			_beam.position = Vector3(mark[1], mark[2] + 17.4, mark[3])
			_beam.spot_range = 260.0
			_beam.spot_angle = 7.0
			_beam.spot_attenuation = 0.4
			_beam.light_color = Color("ffe6b0")
			_beam.light_volumetric_fog_energy = 9.0
			add_child(_beam)
	_build_weather(String(theme.get("particles", "")))
	set_quality(quality)
	apply(clock.hour)


## 0 light, 1 balanced, 2 full. Each tier keeps the art direction and sheds only cost.
func set_quality(value: int) -> void:
	quality = value
	environment.sdfgi_enabled = value >= 2
	environment.sdfgi_use_occlusion = true
	environment.sdfgi_cascades = 4
	environment.sdfgi_min_cell_size = 0.35
	environment.sdfgi_energy = 1.05
	environment.ssao_enabled = value >= 1
	environment.volumetric_fog_enabled = value >= 1
	environment.ssr_enabled = value >= 1
	sun.directional_shadow_max_distance = [90.0, 150.0, 190.0][value] * float(world.theme.get("shadow_reach", 1.0))
	var viewport := get_viewport()
	if viewport:
		viewport.msaa_3d = [Viewport.MSAA_2X, Viewport.MSAA_4X, Viewport.MSAA_4X][value]
		viewport.scaling_3d_mode = Viewport.SCALING_3D_MODE_FSR if value == 0 else Viewport.SCALING_3D_MODE_BILINEAR
		viewport.scaling_3d_scale = 0.77 if value == 0 else 1.0
		viewport.anisotropic_filtering_level = Viewport.ANISOTROPY_8X
	RenderingServer.directional_shadow_atlas_set_size([2048, 4096, 8192][value], false)
	for i in world.blade_layers.size():
		var mm := world.blade_layers[i].multimesh
		mm.visible_instance_count = -1 if value == 2 else int(mm.instance_count * [0.35, 0.7][value])
	for i in _lamps.size():
		_lamps[i].shadow_enabled = i < [0, 2, 4][value]
	if _weather:
		_weather.amount_ratio = [0.4, 0.75, 1.0][value]


func elevation_at(hour: float) -> float:
	var top := float(world.theme.sun_max)
	if hour > 6.0 and hour < 19.5:
		return top * sin(PI * (hour - 6.0) / 13.5)
	var t := fposmod(hour - 19.5, 24.0) / 10.5
	return -26.0 * sin(PI * t)


func apply(hour: float) -> void:
	var theme := world.theme
	var e := elevation_at(hour)
	var a: Array = KEYS[0]
	var b: Array = KEYS[0]
	var t := 0.0
	for i in KEYS.size() - 1:
		if e >= KEYS[i][0]:
			a = KEYS[i]
			b = KEYS[i + 1]
			t = clampf((e - a[0]) / (b[0] - a[0]), 0.0, 1.0)
	var zenith := Color(String(a[1])).lerp(Color(String(b[1])), t)
	var horizon := Color(String(a[2])).lerp(Color(String(b[2])), t)
	var tint := Color(String(a[3])).lerp(Color(String(b[3])), t)
	var energy := lerpf(a[4], b[4], t)
	var ambient := lerpf(a[5], b[5], t)
	var exposure := lerpf(a[6], b[6], t)
	night = smoothstep(5.0, -7.0, e)
	var haze := Color(String(theme.haze))
	var day := 1.0 - night
	horizon = horizon.lerp(haze, 0.35 * day + 0.12 * night)
	if theme.has("grade"):
		var grade: Array = theme.grade
		var pull := float(grade[2]) * (1.0 - night * 0.45)
		zenith = zenith.lerp(Color(String(grade[0])), pull)
		horizon = horizon.lerp(Color(String(grade[1])), pull)
	tint = tint.lerp(Color("ffdca8"), float(theme.warmth) * 0.4 * day)
	var azimuth := deg_to_rad(float(theme.sun_az) + (hour - float(world.data.hour)) * 7.0)
	var el := deg_to_rad(maxf(absf(e), 5.0))
	var up_light := e > -1.5
	if not up_light:
		azimuth += PI * 0.72
		el = deg_to_rad(38.0)
	var toward := Vector3(sin(azimuth) * cos(el), sin(el), -cos(azimuth) * cos(el))
	var wet := float(theme.get("wet", 0.0))
	energy *= lerpf(1.0, 0.72, wet)
	sun.look_at_from_position(toward * 100.0, Vector3.ZERO)
	sun.light_color = tint
	sun.light_energy = energy * smoothstep(0.0, 1.6, absf(e + 1.5))
	sun.light_volumetric_fog_energy = 1.4
	var sun_dir := Vector3(sin(azimuth) * cos(deg_to_rad(e)), sin(deg_to_rad(e)), -cos(azimuth) * cos(deg_to_rad(e)))
	_sky.set_shader_parameter("sun_dir", sun_dir if up_light else Vector3(sin(azimuth - PI * 0.72), sin(deg_to_rad(e)), -cos(azimuth - PI * 0.72)))
	_sky.set_shader_parameter("moon_dir", toward if not up_light else -toward)
	_sky.set_shader_parameter("moon", 0.0 if up_light else 1.0 - wet * 0.5)
	_sky.set_shader_parameter("zenith", zenith)
	_sky.set_shader_parameter("horizon", horizon)
	_sky.set_shader_parameter("below", horizon.darkened(0.35))
	_sky.set_shader_parameter("sun_tint", tint)
	var lit := Color("fffaf0").lerp(tint, 0.35).lerp(Color("6f83b8"), night * 0.86)
	var dark := zenith.lerp(horizon, 0.55).lerp(Color("8f98b8"), 0.35 * day).darkened(0.12 + 0.35 * night)
	_sky.set_shader_parameter("cloud_lit", lit)
	_sky.set_shader_parameter("cloud_dark", dark)
	_sky.set_shader_parameter("stars", night * (1.0 - wet * 0.75))
	_sky.set_shader_parameter("aurora", night * float(theme.get("aurora", 0.0)))
	environment.ambient_light_energy = ambient * float(theme.get("fill", 1.0))
	environment.tonemap_exposure = exposure * float(theme.get("exposure", 1.0))
	environment.fog_light_color = horizon.lerp(zenith, 0.22)
	environment.fog_light_energy = lerpf(0.95, 0.75, night)
	environment.fog_sun_scatter = 0.18 * day
	environment.fog_density = float(theme.get("fog", 0.0011)) * lerpf(1.0, 1.35, night)
	environment.fog_aerial_perspective = 0.35
	environment.volumetric_fog_density = float(theme.get("mist", 0.0018)) * lerpf(1.0, 1.5, night)
	environment.volumetric_fog_albedo = horizon.lerp(Color.WHITE, 0.5)
	environment.volumetric_fog_ambient_inject = 0.35
	RenderingServer.global_shader_parameter_set("p_night", night)
	RenderingServer.global_shader_parameter_set("p_wet", wet)
	RenderingServer.global_shader_parameter_set("p_snow", float(theme.get("snow", 0.0)))
	for lamp in _lamps:
		lamp.light_energy = 2.6 * night * float(lamp.get_meta("power", 1.0))
	if _beam:
		_beam.light_energy = 14.0 * night
		_beam.visible = night > 0.05


func _process(delta: float) -> void:
	if world == null or focus == null:
		return
	apply(clock.hour)
	_drift += delta * 0.006
	_sky.set_shader_parameter("drift", _drift)
	RenderingServer.global_shader_parameter_set("p_focus", focus.global_position)
	if _beam:
		_beam.rotation = Vector3(deg_to_rad(-3.5), _beam.rotation.y + delta * 0.55, 0)
	if _weather:
		_weather.global_position = focus.global_position + Vector3(0, 7, 0) - focus.global_basis.z * 7.0
	_lamp_timer -= delta
	if _lamp_timer <= 0.0:
		_lamp_timer = 0.2
		place_lamps()


## A small pool of real lights follows the rider from lamp to lamp.
func place_lamps() -> void:
	var here := focus.global_position - focus.global_basis.z * 9.0
	var order: Array = []
	if night > 0.03:
		for p in world.lamp_positions:
			var d := p.distance_squared_to(here)
			if d < 6400.0:
				order.append([d, p - Vector3(0, 0.25, 0), LAMP, 1.0])
		for g: Array in world.data.glows:
			var at := Vector3(g[0], g[1], g[2])
			var d := at.distance_squared_to(here)
			if d < 3600.0:
				order.append([d * 1.3, at, Color(String(g[3])), float(g[4])])
		order.sort_custom(func(x, y): return x[0] < y[0])
	for i in _lamps.size():
		_lamps[i].visible = i < order.size()
		if i < order.size():
			_lamps[i].position = order[i][1]
			_lamps[i].light_color = order[i][2]
			_lamps[i].set_meta("power", order[i][3])


func _build_weather(kind: String) -> void:
	if kind.is_empty():
		return
	var spec: Dictionary = {
		"rain": {"n": 2600, "life": 0.9, "size": Vector2(0.008, 0.42), "v": Vector3(0.6, -15, 0.3), "spread": 2.0, "col": Color(0.75, 0.84, 1.0, 0.30), "g": 0.0, "box": Vector3(16, 5, 16)},
		"snow": {"n": 1500, "life": 8.0, "size": Vector2(0.055, 0.055), "v": Vector3(0.5, -1.3, 0.2), "spread": 25.0, "col": Color(1, 1, 1, 0.9), "g": 0.0, "box": Vector3(20, 9, 20), "turb": true},
		"leaves": {"n": 46, "life": 9.0, "size": Vector2(0.11, 0.08), "v": Vector3(1.3, -0.9, 0.5), "spread": 30.0, "col": Color("e8a038"), "g": 0.0, "box": Vector3(18, 6, 18), "turb": true},
		"dust": {"n": 150, "life": 7.0, "size": Vector2(0.03, 0.03), "v": Vector3(1.2, 0.05, 0.4), "spread": 40.0, "col": Color(1.0, 0.86, 0.6, 0.5), "g": 0.0, "box": Vector3(16, 7, 16), "turb": true},
	}[kind]
	_weather = GPUParticles3D.new()
	_weather.amount = spec.n
	_weather.lifetime = spec.life
	_weather.preprocess = spec.life
	_weather.local_coords = false
	_weather.visibility_aabb = AABB(Vector3(-40, -40, -40), Vector3(80, 80, 80))
	_weather.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var process := ParticleProcessMaterial.new()
	process.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	process.emission_box_extents = spec.box
	var v: Vector3 = spec.v
	process.direction = v.normalized()
	process.initial_velocity_min = v.length() * 0.85
	process.initial_velocity_max = v.length() * 1.15
	process.spread = spec.spread
	process.gravity = Vector3.ZERO
	if spec.has("turb"):
		process.turbulence_enabled = true
		process.turbulence_noise_strength = 0.7
		process.turbulence_noise_scale = 4.0
		process.angle_min = -180.0
		process.angle_max = 180.0
	_weather.process_material = process
	var quad := QuadMesh.new()
	quad.size = spec.size
	var m := StandardMaterial3D.new()
	m.albedo_color = spec.col
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.billboard_mode = BaseMaterial3D.BILLBOARD_FIXED_Y if kind == "rain" else BaseMaterial3D.BILLBOARD_PARTICLES
	m.distance_fade_mode = BaseMaterial3D.DISTANCE_FADE_PIXEL_ALPHA
	m.distance_fade_min_distance = 1.0
	m.distance_fade_max_distance = 4.0
	m.proximity_fade_enabled = true
	m.proximity_fade_distance = 0.3
	if kind != "rain":
		var dot := GradientTexture2D.new()
		dot.fill = GradientTexture2D.FILL_RADIAL
		dot.fill_from = Vector2(0.5, 0.5)
		dot.fill_to = Vector2(0.5, 0.0)
		var g := Gradient.new()
		g.set_color(0, Color.WHITE)
		g.set_color(1, Color(1, 1, 1, 0))
		g.add_point(0.55, Color.WHITE)
		dot.gradient = g
		m.albedo_texture = dot
	quad.material = m
	_weather.draw_pass_1 = quad
	add_child(_weather)
