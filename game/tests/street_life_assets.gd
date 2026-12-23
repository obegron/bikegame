extends SceneTree

const StreetLife = preload("res://src/world/street_life_manager.gd")

func _initialize() -> void:
	_run.call_deferred()

func _run() -> void:
	var factory := Node3D.new()
	factory.set_script(StreetLife)
	var monaco := Node3D.new()
	monaco.set_script(preload("res://src/world/monaco_street_life.gd"))
	var actors: Array[Node3D] = []
	for index in 5:
		actors.append(factory._create_car(index))
	for index in 4:
		actors.append(factory._create_pedestrian(index))
	actors.append(factory._create_animal(0))
	actors.append(factory._create_animal(2))
	for species in ["horse", "cow", "pig", "goose"]:
		actors.append(factory._create_farm_animal(species, 0))
	actors.append(monaco._create_formula(0))
	monaco.free()
	for actor in actors:
		var meshes := actor.find_children("*", "MeshInstance3D", true, false)
		assert(meshes.size() == 1, "Each actor must have one combined mesh")
		var material: Material = meshes[0].material_override
		assert(material is ShaderMaterial and actor.motion_material == material)
		var tags := {}
		for uv in meshes[0].mesh.surface_get_arrays(0)[Mesh.ARRAY_TEX_UV]:
			tags[roundi(uv.x * 16)] = true
		var expected := [5, 6, 7, 8]
		if actor.has_meta("vehicle_type"):
			expected = [1, 2, 4] if actor.get_meta("vehicle_type") == "formula" else [1, 2, 3, 4]
		elif actor.has_meta("species"):
			expected = [1, 3, 4, 5] if actor.get_meta("species") == "goose" else [1, 2, 3, 4]
		for part in expected:
			assert(tags.has(part), "Missing moving component %d" % part)
		var mesh: Mesh = meshes[0].mesh
		assert(mesh.get_surface_count() == 1, "One draw surface per actor")
		var arrays := mesh.surface_get_arrays(0)
		assert(arrays[Mesh.ARRAY_INDEX].size() / 3 <= 5000, "Triangle budget")
		assert(arrays[Mesh.ARRAY_COLOR].size() > 0, "Vertex palette must survive export")
		var bounds := mesh.get_aabb()
		assert(absf(bounds.position.y) < 0.035, "Grounded Y-up export")
		assert(bounds.size.y < 2.6 and bounds.size.y > 0.7, "Correct world scale")
	var duplicate: Node3D = factory._create_car(5)
	assert(duplicate.find_children("*", "MeshInstance3D", true, false)[0].mesh == actors[0].find_children("*", "MeshInstance3D", true, false)[0].mesh, "Repeated vehicles share mesh memory")
	assert(duplicate.motion_material != actors[0].motion_material, "Each car has its own wheel phase")
	duplicate.free()
	await _test_motion(factory)
	if "--capture" in OS.get_cmdline_user_args():
		await _capture(actors)
	else:
		for actor in actors: actor.free()
	factory.free()
	print("Street-life assets passed: 16 grounded models, one surface each, shared resources, <= 5000 triangles.")
	quit()

func _capture(actors: Array[Node3D]) -> void:
	root.size = Vector2i(1440, 960)
	var stage := Node3D.new()
	root.add_child(stage)
	var environment := WorldEnvironment.new()
	environment.environment = Environment.new()
	environment.environment.background_mode = Environment.BG_COLOR
	environment.environment.background_color = Color("bfd9de")
	environment.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.environment.ambient_light_color = Color("c9e2ed")
	environment.environment.ambient_light_energy = 0.35
	stage.add_child(environment)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-45, -30, 0)
	sun.light_color = Color("fff0d5")
	sun.light_energy = 0.72
	sun.shadow_enabled = true
	stage.add_child(sun)
	var floor_mesh := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(35, 22)
	floor_mesh.mesh = plane
	var material := StandardMaterial3D.new()
	material.albedo_color = Color("8fae9f")
	floor_mesh.material_override = material
	stage.add_child(floor_mesh)
	for i in actors.size():
		var actor := actors[i]
		actor.process_mode = Node.PROCESS_MODE_DISABLED
		stage.add_child(actor)
		var offset := 0.52 if actor.has_meta("vehicle_type") else (0.9 if i < 9 else (0.45 if i < 11 else 0.0))
		actor.position = Vector3(float(i % 5) * 4.1 - 8.2, offset, float(i / 5) * 4.7 - 4.7)
		if actor.get_meta("vehicle_type", "") == "formula":
			actor.position = Vector3(6, offset, -9)
		actor.rotation.y = 0.29
	var camera := Camera3D.new()
	stage.add_child(camera)
	camera.position = Vector3(6, 12, -25)
	camera.look_at(Vector3(0, .6, 0))
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 17
	for frame in 8: await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png("/tmp/bikegame_street_life.png")
	stage.queue_free()
	await process_frame

func _test_motion(factory: Node3D) -> void:
	var person = factory._create_pedestrian(0)
	var car = factory._create_car(0)
	var path: Array[Vector3] = [Vector3.ZERO, Vector3.FORWARD * 20.0,
		Vector3(20, 0, -20), Vector3.RIGHT * 20.0]
	var dog = factory._create_animal(0)
	var cow = factory._create_farm_animal("cow", 0)
	dog.position.x = -6
	cow.position.x = 6
	dog.configure(path, 1)
	cow.configure(path, 1, 0.48)
	root.add_child(dog)
	root.add_child(cow)
	person.configure(path, 1)
	car.configure(path, 0, 5.0)
	root.add_child(person)
	root.add_child(car)
	for frame in 20:
		await physics_frame
	assert(person.motion_material.get_shader_parameter("stride") > 0.9)
	assert(person.motion_material.get_shader_parameter("phase") > 0.0)
	assert(car.motion_material.get_shader_parameter("phase") > 0.0)
	for animal in [dog, cow]:
		assert(animal.motion_material.get_shader_parameter("stride") > 0.9)
		assert(animal.motion_material.get_shader_parameter("phase") > 0.0)
		animal.wander_speed = 0.0
	var idle_start: float = cow.motion_material.get_shader_parameter("clock")
	person.walk_speed = 0.0
	for frame in 14:
		await physics_frame
	assert(is_zero_approx(person.motion_material.get_shader_parameter("stride")))
	assert(cow.motion_material.get_shader_parameter("clock") > idle_start)
	for animal in [dog, cow]:
		assert(is_zero_approx(animal.motion_material.get_shader_parameter("stride")))
		animal.free()
	person.free()
	car.free()
