extends SceneTree
## Photographs the cast: contact sheets while sculpting, and the customer portraits.
##   godot --path game --script res://tests/cast_studio.gd -- --glb X.glb --out DIR --shots "sheet:a,b,c;face:a;body:a"

var _args := {}


func _initialize() -> void:
	var list := OS.get_cmdline_user_args()
	for i in range(0, list.size() - 1, 2):
		_args[list[i].trim_prefix("--")] = list[i + 1]
	_run.call_deferred()


func _run() -> void:
	var size: PackedStringArray = String(_args.get("size", "1600x900")).split("x")
	var view := SubViewport.new()
	view.size = Vector2i(int(size[0]), int(size[1]))
	view.msaa_3d = Viewport.MSAA_8X
	view.own_world_3d = true
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(view)
	RenderingServer.directional_shadow_atlas_set_size(8192, true)
	var stage := Node3D.new()
	view.add_child(stage)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(String(_args.get("back", "#b9c9c4")))
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("c9d6ee")
	env.ambient_light_energy = 0.62
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 1.25
	env.ssao_enabled = true
	env.ssao_radius = 0.15
	env.adjustment_enabled = true
	env.adjustment_saturation = 1.18
	env.adjustment_contrast = 1.05
	var we := WorldEnvironment.new()
	we.environment = env
	stage.add_child(we)
	for l: Array in [[Vector3(-34, 38, 0), Color("ffe2b8"), 1.9, true], [Vector3(-12, -70, 0), Color("a9c6ff"), 0.45, false], [Vector3(-25, 160, 0), Color("ffd0a0"), 0.9, false]]:
		var sun := DirectionalLight3D.new()
		sun.rotation_degrees = l[0]
		sun.light_color = l[1]
		sun.light_energy = l[2]
		sun.shadow_enabled = l[3]
		sun.directional_shadow_max_distance = 30.0
		sun.shadow_blur = 1.6
		stage.add_child(sun)
	var floor_mesh := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(200, 200)
	floor_mesh.mesh = plane
	var floor_paint := StandardMaterial3D.new()
	floor_paint.albedo_color = env.background_color.darkened(0.08)
	floor_mesh.material_override = floor_paint
	stage.add_child(floor_mesh)
	var camera := Camera3D.new()
	stage.add_child(camera)
	camera.make_current()
	var models := {}
	var glb := String(_args.glb)
	var made: Node
	if glb.begins_with("res://"):
		made = load(glb).instantiate()
	else:
		var doc := GLTFDocument.new()
		var state := GLTFState.new()
		doc.append_from_file(glb, state)
		made = doc.generate_scene(state)
	for m: Node in made.find_children("*", "", true, false):
		if m is MeshInstance3D:
			models[String(m.name)] = m.mesh
		elif m is ImporterMeshInstance3D:
			models[String(m.name)] = m.mesh.get_mesh()
	var material := ShaderMaterial.new()
	material.shader = load("res://assets/shaders/paint/%s.gdshader" % _args.get("shader", "person"))
	material.set_shader_parameter("noise_tex", load("res://assets/paint/noise.png"))
	var table := {}
	if _args.has("group"):
		table = JSON.parse_string(FileAccess.get_file_as_string("res://assets/cast/cast.json"))[_args.group]
	var out := String(_args.out)
	DirAccess.make_dir_recursive_absolute(out)
	var yaw := float(_args.get("yaw", 200.0))
	for shot: String in String(_args.shots).split(";"):
		var mode := shot.get_slice(":", 0)
		var names: PackedStringArray = shot.get_slice(":", 1).split(",") if shot.get_slice(":", 1) != "*" else PackedStringArray(models.keys())
		var shown := names.size() if mode != "portrait" else 1
		var group := Node3D.new()
		stage.add_child(group)
		var gap := float(_args.get("gap", 0.82))
		var top := 0.0
		for i in shown:
			var actor := MeshInstance3D.new()
			actor.mesh = models[names[i]]
			actor.material_override = material
			var info: Dictionary = table.get(names[i], {})
			if info.has("front"):
				actor.material_override = material.duplicate()
				for key in ["front", "back", "radius", "hip"]:
					if info.has(key):
						actor.material_override.set_shader_parameter(key, info[key])
				if info.has("neck"):
					actor.material_override.set_shader_parameter("neck", Vector2(info.neck[0], info.neck[1]))
					actor.material_override.set_shader_parameter("tail", Vector2(info.tail[0], info.tail[1]))
					actor.material_override.set_shader_parameter("reach_down", info.graze)
			if _args.get("shader", "") == "motor":
				actor.set_instance_shader_parameter("paint", Color(["d9694f", "2f8a8a", "e8b04a", "ece4d2", "5f7fc4", "7a9c5a"][i % 6]))
			actor.position.x = (i - (shown - 1) * 0.5) * gap
			actor.rotation_degrees.y = yaw
			group.add_child(actor)
			top = maxf(top, actor.mesh.get_aabb().end.y)
			for key in ["phase", "stride", "wave", "gaze", "clock", "steer", "graze", "braking"]:
				if _args.has(key):
					actor.set_instance_shader_parameter(key, float(_args[key]) + (i * 0.17 if key == "phase" else 0.0))
		if mode == "portrait":
			_portrait(stage, group, camera, env, names[0], names[1])
			floor_mesh.visible = false
		elif mode == "face":
			camera.fov = 22
			camera.position = Vector3(0.0, 1.52, 1.62)
			camera.look_at(Vector3(0, 1.505, 0))
			floor_mesh.visible = false
		else:
			floor_mesh.visible = true
			var wide := names.size() * gap
			camera.fov = 24
			var far := maxf(wide * 0.5 / tan(deg_to_rad(12)) / (float(size[0]) / float(size[1])), top * 0.62 / tan(deg_to_rad(12))) + 0.6
			camera.position = Vector3(0, top * 0.75 + far * float(_args.get("lift", 0.06)), far)
			camera.look_at(Vector3(0, top * 0.5, 0))
		for i in 12:
			await process_frame
		var file := "%s/%s_%s.png" % [out, mode, names[0]] if mode != "portrait" else "%s/%s.png" % [out, names[1]]
		var picture := view.get_texture().get_image()
		if mode == "portrait":
			picture.resize(512, 512, Image.INTERPOLATE_LANCZOS)
		picture.convert(Image.FORMAT_RGB8)
		picture.save_png(file)
		group.queue_free()
	quit()


## Backdrops are little worlds of their own: garden, studio, ward at night, harbour, music room, studio lamp, farm.
const SETS := {
	"marta": ["#dfe3b4", "#7f9a5a", -14.0], "leon": ["#cfe0dc", "#6f9a9a", 12.0], "amina": ["#e6c7b8", "#a86f74", -12.0], "erik": ["#cfdde4", "#6c8ba0", 13.0],
	"mei": ["#e8d9e4", "#9a86a8", -10.0], "samira": ["#f2d9a8", "#cf9a5a", 12.0], "elin": ["#f0e2b0", "#a9b06a", -13.0],
}


func _portrait(stage: Node3D, group: Node3D, camera: Camera3D, env: Environment, who: String, _file: String) -> void:
	var look: Array = SETS[who]
	var turn: float = look[2]
	var actor: MeshInstance3D = group.get_child(0)
	actor.rotation_degrees.y = 180.0 + turn
	actor.set_instance_shader_parameter("gaze", deg_to_rad(-turn * 0.45))
	var top := actor.mesh.get_aabb().end.y
	camera.fov = 20
	camera.position = Vector3(0.0, 1.57, 1.62)
	camera.look_at(Vector3(0, lerpf(1.55, top - 0.25, 0.45), 0))
	env.background_color = Color(String(look[0]))
	env.adjustment_saturation = 1.08
	env.tonemap_exposure = 1.12
	var back := MeshInstance3D.new()
	var quad := QuadMesh.new()
	quad.size = Vector2(2.6, 2.6)
	back.mesh = quad
	back.position = Vector3(0, 1.5, -1.3)
	var paint := ShaderMaterial.new()
	paint.shader = Shader.new()
	paint.shader.code = """shader_type spatial;
render_mode unshaded;
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform vec3 light : source_color;
uniform vec3 dark : source_color;
void fragment() {
	vec2 p = UV - vec2(0.44, 0.40);
	float strokes = texture(noise_tex, UV * vec2(1.1, 0.8) + vec2(0.13)).g * 0.55 + texture(noise_tex, UV * vec2(3.4, 1.7)).r * 0.45;
	float d = length(p * vec2(1.0, 1.15)) * 2.1 + (strokes - 0.5) * 0.75;
	ALBEDO = mix(light, dark, smoothstep(0.28, 1.0, d)) * mix(0.93, 1.05, strokes);
}"""
	paint.set_shader_parameter("noise_tex", load("res://assets/paint/noise.png"))
	paint.set_shader_parameter("light", Color(String(look[0])))
	paint.set_shader_parameter("dark", Color(String(look[1])))
	back.material_override = paint
	group.add_child(back)
