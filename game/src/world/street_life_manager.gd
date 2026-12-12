extends Node3D

const TrafficAgentScript = preload("res://src/agents/traffic_agent.gd")
const PedestrianAgentScript = preload("res://src/agents/pedestrian_agent.gd")
const WildlifeAgentScript = preload("res://src/agents/wildlife_agent.gd")
const FarmAnimalAgentScript = preload("res://src/agents/farm_animal_agent.gd")
const BirdAgentScript = preload("res://src/agents/bird_agent.gd")
const TrafficSignalScript = preload("res://src/world/traffic_signal_controller.gd")

@export var clock_path: NodePath

@onready var _clock = get_node(clock_path)

var _traffic: Array[Node3D] = []
var _pedestrians: Array[Node3D] = []
var _wildlife: Array[Node3D] = []
var _farm_animals: Array[Node3D] = []
var _birds: Array[Node3D] = []
var _traffic_signals: Array[Node3D] = []


func _ready() -> void:
	_spawn_traffic_signals()
	_spawn_traffic()
	_spawn_pedestrians()
	_spawn_wildlife()
	_spawn_farm_animals()
	_spawn_birds()
	_clock.phase_changed.connect(_apply_density)
	_apply_density(_clock.get_phase())


func get_agent_counts() -> Dictionary:
	return {
		"traffic": _count_active(_traffic),
		"pedestrians": _count_active(_pedestrians),
		"wildlife": _count_active(_wildlife),
		"farm_animals": _count_active(_farm_animals),
		"birds": _count_active(_birds),
	}


func _spawn_traffic_signals() -> void:
	var signal_data := [
		[Vector3(0.0, 0.0, 78.0), 0.0],
		[Vector3(58.0, 0.0, 78.0), 5.6],
		[Vector3(58.0, 0.0, -54.0), 11.2],
	]
	for index in signal_data.size():
		var signal_controller := Node3D.new()
		signal_controller.name = "TrafficSignals%02d" % index
		signal_controller.set_script(TrafficSignalScript)
		signal_controller.configure(signal_data[index][0], signal_data[index][1])
		add_child(signal_controller)
		_traffic_signals.append(signal_controller)


func _spawn_traffic() -> void:
	# Each loop traces the road centrelines laid out in delivery_city.gd.
	# Cars drive in the right-hand lane via the agent's lane offset, so the two
	# loops that share South avenue use opposite lanes instead of meeting
	# head-on.
	var old_town_ring: Array[Vector3] = [
		Vector3(-44.0, 0.52, 48.0),
		Vector3(-45.0, 0.52, 29.0),
		Vector3(-55.0, 0.52, 8.0),
		Vector3(-49.0, 0.52, -14.0),
		Vector3(-53.0, 0.52, -35.0),
		Vector3(-48.0, 0.52, -54.0),
		Vector3(-21.0, 0.52, -58.0),
		Vector3(8.0, 0.52, -54.0),
		Vector3(31.0, 0.52, -57.0),
		Vector3(48.0, 0.52, -54.0),
		Vector3(49.0, 0.52, -37.0),
		Vector3(49.0, 0.52, -16.0),
		Vector3(49.0, 0.52, 4.0),
		Vector3(48.0, 0.52, 27.0),
		Vector3(44.0, 0.52, 48.0),
		Vector3(26.0, 0.52, 52.0),
		Vector3(5.0, 0.52, 49.0),
		Vector3(-20.0, 0.52, 53.0),
	]
	var garden_hill_loop: Array[Vector3] = [
		Vector3(58.0, 0.52, 78.0),
		Vector3(118.0, 0.52, 78.0),
		Vector3(123.4, 0.52, 72.6),
		Vector3(129.0, 0.52, 67.0),
		Vector3(147.0, 0.52, 38.0),
		Vector3(143.0, 0.52, 2.0),
		Vector3(128.0, 0.52, -34.0),
		Vector3(104.0, 0.52, -54.0),
		Vector3(58.0, 0.52, -54.0),
	]
	var south_boulevard_loop: Array[Vector3] = [
		Vector3(-122.0, 0.52, 78.0),
		Vector3(-126.8, 0.52, 83.8),
		Vector3(-137.0, 0.52, 96.0),
		Vector3(-128.0, 0.52, 117.0),
		Vector3(-82.0, 0.52, 122.75),
		Vector3(-64.0, 0.52, 124.0),
		Vector3(0.0, 0.52, 124.0),
		Vector3(76.0, 0.52, 119.0),
		Vector3(124.0, 0.52, 101.0),
		Vector3(119.9, 0.52, 85.3),
		Vector3(118.0, 0.52, 78.0),
		Vector3(0.0, 0.52, 78.0),
	]
	var loops: Array = [
		[old_town_ring, 1.35, 4.2, 5],
		[garden_hill_loop, 1.75, 5.1, 5],
		[south_boulevard_loop, 1.75, 5.1, 4],
	]
	var car_index := 0
	for loop_data: Array in loops:
		var route: Array[Vector3] = loop_data[0]
		var count := int(loop_data[3])
		for slot in count:
			var car := _create_car(car_index)
			car.configure(route, 0, float(loop_data[2]) + float(slot % 2) * 0.35, float(loop_data[1]))
			add_child(car)
			car.place_at_fraction(float(slot) / float(count) + 0.03)
			_traffic.append(car)
			car_index += 1


func _spawn_pedestrians() -> void:
	var routes: Array[Array] = [
		[
			Vector3(-16.5, 0.9, 5.5),
			Vector3(16.5, 0.9, 5.5),
			Vector3(16.5, 0.9, -20.0),
			Vector3(-16.5, 0.9, -20.0),
		],
		[
			Vector3(-62.5, 0.9, 70.0),
			Vector3(-62.5, 0.9, 23.0),
			Vector3(-62.5, 0.9, -49.0),
			Vector3(-62.5, 0.9, -76.0),
		],
		[
			Vector3(64.0, 0.9, 43.0),
			Vector3(84.0, 0.9, 43.0),
			Vector3(84.0, 0.9, 1.0),
			Vector3(64.0, 0.9, 1.0),
		],
		[
			Vector3(-7.5, 0.9, 114.0),
			Vector3(7.5, 0.9, 114.0),
			Vector3(7.5, 0.9, 96.0),
			Vector3(-7.5, 0.9, 96.0),
		],
		[
			Vector3(-85.0, 0.9, -128.0),
			Vector3(-25.0, 0.9, -128.0),
			Vector3(30.0, 0.9, -131.0),
			Vector3(82.0, 0.9, -126.0),
		],
		[
			Vector3(112.0, 0.9, 83.0),
			Vector3(132.0, 0.9, 69.0),
			Vector3(145.0, 0.9, 42.0),
			Vector3(138.0, 0.9, 18.0),
		],
	]
	for index in 24:
		var route_index := index % routes.size()
		var typed_route: Array[Vector3] = []
		typed_route.assign(routes[route_index])
		var segment_index := int(index / routes.size()) % typed_route.size()
		var next_index := (segment_index + 1) % typed_route.size()
		var progress := 0.15 + float(index % 4) * 0.2
		var pedestrian := _create_pedestrian(index)
		pedestrian.configure(typed_route, next_index)
		pedestrian.position = typed_route[segment_index].lerp(typed_route[next_index], progress)
		add_child(pedestrian)
		_pedestrians.append(pedestrian)


func _spawn_wildlife() -> void:
	var garden_route: Array[Vector3] = [
		Vector3(66.0, 0.45, 3.0),
		Vector3(80.0, 0.45, 8.0),
		Vector3(68.0, 0.45, 19.0),
		Vector3(81.0, 0.45, 31.0),
		Vector3(67.0, 0.45, 41.0),
	]
	var orchard_route: Array[Vector3] = [
		Vector3(-160.0, 0.45, 74.0),
		Vector3(-144.0, 0.45, 55.0),
		Vector3(-157.0, 0.45, 29.0),
		Vector3(-137.0, 0.45, 5.0),
		Vector3(-153.0, 0.45, -19.0),
	]
	for index in 8:
		var route := garden_route if index < 4 else orchard_route
		var animal := _create_animal(index)
		animal.configure(route, index % route.size())
		animal.position = route[index % route.size()]
		add_child(animal)
		_wildlife.append(animal)


func _spawn_farm_animals() -> void:
	var animal_data: Array[Dictionary] = [
		{
			"species": "horse",
			"route": [
				Vector3(-132.0, 0.0, 30.0),
				Vector3(-124.0, 0.0, 29.0),
				Vector3(-123.0, 0.0, 37.0),
				Vector3(-128.0, 0.0, 43.0),
				Vector3(-133.0, 0.0, 39.0),
			],
			"speed": 0.82,
		},
		{
			"species": "cow",
			"route": [
				Vector3(-132.0, 0.0, 49.5),
				Vector3(-125.0, 0.0, 51.0),
				Vector3(-121.0, 0.0, 47.0),
				Vector3(-126.0, 0.0, 42.5),
				Vector3(-133.0, 0.0, 44.0),
			],
			"speed": 0.48,
		},
		{
			"species": "pig",
			"route": [
				Vector3(-120.0, 0.0, 49.5),
				Vector3(-114.5, 0.0, 51.0),
				Vector3(-109.0, 0.0, 48.5),
				Vector3(-114.0, 0.0, 46.0),
			],
			"speed": 0.58,
		},
		{
			"species": "pig",
			"route": [
				Vector3(-116.0, 0.0, 46.0),
				Vector3(-109.0, 0.0, 47.5),
				Vector3(-112.0, 0.0, 51.0),
				Vector3(-119.0, 0.0, 50.0),
			],
			"speed": 0.62,
		},
	]
	var goose_route: Array[Vector3] = [
		Vector3(-132.0, 0.0, 48.0),
		Vector3(-130.0, 0.0, 44.0),
		Vector3(-126.0, 0.0, 44.0),
		Vector3(-124.0, 0.0, 49.0),
		Vector3(-128.0, 0.0, 52.0),
	]
	for index in 5:
		animal_data.append({
			"species": "goose",
			"route": goose_route,
			"speed": 0.48 + float(index % 2) * 0.05,
		})

	var species_counts := {}
	for data: Dictionary in animal_data:
		var species := String(data.species)
		var species_index := int(species_counts.get(species, 0))
		species_counts[species] = species_index + 1
		var animal := _create_farm_animal(species, species_index)
		var route: Array[Vector3] = []
		route.assign(data.route)
		var start_index := species_index % route.size()
		if species == "goose":
			start_index = species_index
		animal.configure(route, start_index, float(data.speed))
		animal.position = route[start_index]
		add_child(animal)
		_farm_animals.append(animal)


func _spawn_birds() -> void:
	var flock_centers := [
		Vector3(-34.0, 17.5, -104.0),
		Vector3(0.0, 20.0, -4.0),
		Vector3(74.0, 15.5, 21.0),
	]
	for index in 9:
		var flock_index := index / 3
		var bird := _create_bird(index)
		bird.configure(
			flock_centers[flock_index],
			9.5 + float(index % 3) * 2.1,
			0.28 + float(index % 3) * 0.035,
			float(index % 3) * TAU / 3.0 + float(flock_index) * 0.45
		)
		add_child(bird)
		_birds.append(bird)


# Cached PackedScenes share imported meshes and materials between every agent.
const VEHICLE_TYPES := ["car", "taxi", "bus", "pickup", "truck"]
const VEHICLE_LENGTHS := [3.35, 3.35, 4.5, 3.75, 3.9]
# The exported actors were authored at inconsistent scales: geese stood as
# tall as the cows, dogs and foxes were two metres long, and pedestrians
# towered over the rider's 1.6m eye line. These factors bring every species
# into one believable world scale while keeping the chunky toy proportions.
const ACTOR_SCALES := {
	"person_0": 0.87,
	"person_1": 0.87,
	"person_2": 0.87,
	"person_3": 0.87,
	"dog": 0.52,
	"fox": 0.48,
	"goose": 0.5,
	"pig": 0.82,
	"cow": 0.8,
	"horse": 0.86,
}
var _actor_scenes: Dictionary = {}


func _add_actor_visual(body: Node3D, asset: String, ground_offset: float) -> void:
	if not _actor_scenes.has(asset):
		_actor_scenes[asset] = load("res://assets/models/street_life/%s.glb" % asset)
	var visual_root := Node3D.new()
	visual_root.name = "VisualRoot"
	body.add_child(visual_root)
	var model: Node3D = _actor_scenes[asset].instantiate()
	var actor_scale := float(ACTOR_SCALES.get(asset, 1.0))
	for mesh_instance in model.find_children("*", "MeshInstance3D", true, false):
		if body.has_meta("vehicle_type") or asset.begins_with("person_"):
			var motion := ShaderMaterial.new()
			motion.shader = preload("res://assets/shaders/street_motion.gdshader")
			body.motion_material = motion
			if body.has_meta("vehicle_type"):
				motion.set_shader_parameter("axle", 1.55 if asset == "formula" else body.vehicle_length * 0.5 - 0.695)
			mesh_instance.material_override = motion
			mesh_instance.extra_cull_margin = 0.45
		else:
			body.setup_motion(asset, actor_scale)
			mesh_instance.material_override = body.motion_material
			mesh_instance.extra_cull_margin = 0.4
	model.position.y = -ground_offset
	model.scale = Vector3.ONE * actor_scale
	visual_root.add_child(model)


func _create_car(index: int) -> CharacterBody3D:
	var kind := posmod(index, VEHICLE_TYPES.size())
	var body := CharacterBody3D.new()
	body.name = "Car%02d" % index
	body.set_script(TrafficAgentScript)
	body.set_meta("vehicle_type", VEHICLE_TYPES[kind])
	body.vehicle_length = VEHICLE_LENGTHS[kind]
	body.collision_layer = 2
	# Vehicles must block each other as well as scenery.
	body.collision_mask = 3
	var height := 1.9 if kind == 2 or kind == 4 else 1.45
	_set_actor_collision(body, Vector3(1.96, height, VEHICLE_LENGTHS[kind]), height * 0.5 - 0.52)
	_add_actor_visual(body, VEHICLE_TYPES[kind], 0.52)
	if kind == 0:
		var finishes := [Color("dc7062"), Color("227e88"), Color("6984cc"), Color("b74738")]
		body.motion_material.set_shader_parameter("paint", finishes[int(index / VEHICLE_TYPES.size()) % finishes.size()])
	return body


func _create_pedestrian(index: int) -> CharacterBody3D:
	var body := CharacterBody3D.new()
	body.name = "Pedestrian%02d" % index
	body.set_script(PedestrianAgentScript)
	body.collision_layer = 4
	body.collision_mask = 1
	var shape := CapsuleShape3D.new()
	shape.radius = 0.3
	shape.height = 1.65
	var collision := CollisionShape3D.new()
	collision.shape = shape
	body.add_child(collision)
	_add_actor_visual(body, "person_%d" % posmod(index, 4), 0.9)
	return body


func _create_animal(index: int) -> CharacterBody3D:
	var species := "dog" if index < 2 else "fox"
	var body := CharacterBody3D.new()
	body.name = species.capitalize()
	body.set_script(WildlifeAgentScript)
	body.set_meta("species", species)
	body.collision_layer = 8
	body.collision_mask = 1
	_set_actor_collision(body, Vector3(0.36, 0.5, 1.0), 0.0)
	_add_actor_visual(body, species, 0.45)
	return body


func _create_farm_animal(species: String, index: int) -> CharacterBody3D:
	var body := CharacterBody3D.new()
	body.name = "Farm%s%02d" % [species.capitalize(), index]
	body.set_script(FarmAnimalAgentScript)
	body.collision_layer = 8
	body.collision_mask = 1
	body.set_meta("species", species)
	var size: Vector3 = {
		"horse": Vector3(0.86, 2.0, 2.4),
		"cow": Vector3(0.9, 1.65, 2.2),
		"pig": Vector3(0.55, 0.9, 1.35),
		"goose": Vector3(0.3, 0.7, 0.5),
	}[species]
	_set_actor_collision(body, size, size.y * 0.5)
	_add_actor_visual(body, species, 0.0)
	return body


func _set_actor_collision(body: CharacterBody3D, size: Vector3, center_y: float) -> void:
	var shape := BoxShape3D.new()
	shape.size = size
	var collision := CollisionShape3D.new()
	collision.name = "CollisionShape3D"
	collision.position.y = center_y
	collision.shape = shape
	body.add_child(collision)


func _create_bird(index: int) -> Node3D:
	var bird := Node3D.new()
	bird.name = "Bird%02d" % index
	bird.set_script(BirdAgentScript)
	var is_gull := index < 3
	var body_color := Color("e3e1d4") if is_gull else Color("65727a")
	var wing_color := Color("c7ccd0") if is_gull else Color("53616a")
	var body_material := _material(body_color)
	var wing_material := _material(wing_color)
	wing_material.cull_mode = BaseMaterial3D.CULL_DISABLED

	var body_mesh := CapsuleMesh.new()
	body_mesh.radius = 0.1
	body_mesh.height = 0.42
	body_mesh.radial_segments = 8
	body_mesh.rings = 4
	var body := MeshInstance3D.new()
	body.rotation_degrees.x = 90.0
	body.mesh = body_mesh
	body.material_override = body_material
	body.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	bird.add_child(body)

	var head_mesh := SphereMesh.new()
	head_mesh.radius = 0.105
	head_mesh.height = 0.21
	head_mesh.radial_segments = 8
	head_mesh.rings = 4
	var head := MeshInstance3D.new()
	head.position.z = -0.23
	head.mesh = head_mesh
	head.material_override = body_material
	head.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	bird.add_child(head)

	var left_wing := MeshInstance3D.new()
	left_wing.name = "LeftWing"
	left_wing.mesh = _bird_wing_mesh(1.0)
	left_wing.material_override = wing_material
	left_wing.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	bird.add_child(left_wing)
	var right_wing := MeshInstance3D.new()
	right_wing.name = "RightWing"
	right_wing.mesh = _bird_wing_mesh(-1.0)
	right_wing.material_override = wing_material
	right_wing.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	bird.add_child(right_wing)
	return bird


func _bird_wing_mesh(side: float) -> ArrayMesh:
	var vertices := PackedVector3Array([
		Vector3(0.0, 0.02, -0.06),
		Vector3(side * 0.56, 0.0, 0.1),
		Vector3(side * 0.15, 0.02, 0.32),
	])
	var normals := PackedVector3Array([Vector3.UP, Vector3.UP, Vector3.UP])
	var indices := PackedInt32Array([0, 1, 2])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_INDEX] = indices
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


func _apply_density(phase: String) -> void:
	var traffic_count := 10
	var pedestrian_count := 16
	var wildlife_count := 6
	var bird_count := 7
	match phase:
		"morning":
			traffic_count = 12
			pedestrian_count = 18
			wildlife_count = 8
			bird_count = 9
		"noon":
			traffic_count = 14
			pedestrian_count = 24
			wildlife_count = 4
			bird_count = 8
		"sunset":
			traffic_count = 13
			pedestrian_count = 21
			wildlife_count = 6
			bird_count = 5
		"night":
			traffic_count = 5
			pedestrian_count = 7
			wildlife_count = 2
			bird_count = 0
	for index in _traffic.size():
		_set_agent_active(_traffic[index], index < traffic_count)
	for index in _pedestrians.size():
		_set_agent_active(_pedestrians[index], index < pedestrian_count)
	for index in _wildlife.size():
		_set_agent_active(_wildlife[index], index < wildlife_count)
	for index in _birds.size():
		_set_agent_active(_birds[index], index < bird_count)


func _set_agent_active(agent: Node3D, active: bool) -> void:
	agent.visible = active
	agent.process_mode = Node.PROCESS_MODE_INHERIT if active else Node.PROCESS_MODE_DISABLED
	var collision := agent.get_node_or_null("CollisionShape3D") as CollisionShape3D
	if collision != null:
		collision.disabled = not active


func _count_active(agents: Array[Node3D]) -> int:
	var total := 0
	for agent in agents:
		if agent.process_mode != Node.PROCESS_MODE_DISABLED:
			total += 1
	return total


func _material(color: Color) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = 0.75
	return material
