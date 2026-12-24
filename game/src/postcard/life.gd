extends Node3D
class_name PostcardLife
## Cars, walkers, grazing animals and the waiting customer.

const CAST := "res://assets/cast/%s.glb"
const SHADER := "res://assets/shaders/paint/%s.gdshader"
const FLEET := {
	"porto": ["mini", "scooter", "ape", "hatch", "mini", "pickup"], "tulpen": ["hatch", "van"], "alpen": ["pickup", "estate", "bus"],
	"kasumi": ["taxi", "kei", "hatch", "taxi", "van"], "nordlys": ["estate", "pickup"], "tamrit": [],
	"mayari": ["jeepney", "tricycle", "scooter", "tricycle", "jeepney", "kei"], "vernara": ["scooter", "ape", "mini", "scooter"],
}
const SPACING := {"porto": 95.0, "tulpen": 190.0, "alpen": 170.0, "kasumi": 80.0, "nordlys": 190.0, "tamrit": 0.0, "mayari": 92.0, "vernara": 130.0}
const WALKERS := {"porto": 46, "tulpen": 34, "alpen": 28, "kasumi": 54, "nordlys": 20, "tamrit": 48, "mayari": 48, "vernara": 50}
const PAINTS := ["d9694f", "2f8a8a", "5f7fc4", "e8b04a", "ece4d2", "7a9c5a"]
const FLEET_PAINTS := {"mayari": ["f2c23a", "e0523a", "2f8fb0", "5aa05a", "f4ead2"], "vernara": ["f0e4cc", "cf4a34", "8fb8a8", "e8b04a", "5a86a8"]}
## Everyday companions on a short lead.
const PETS := {"porto": ["dog", "dog_grey"], "tulpen": ["dog", "dog_grey"], "alpen": ["dog_grey"], "kasumi": ["dog_shiba"], "nordlys": ["dog_grey"], "tamrit": ["goat"], "mayari": ["dog"], "vernara": ["dog"]}
## Baked herds name a species; each place has its own breeds.
const BREEDS := {
	"horse": {"tamrit": ["camel"], "*": ["horse", "horse", "horse_grey"]},
	"cow": {"alpen": ["cow_alp"], "tulpen": ["cow_black", "cow"], "*": ["cow"]},
	"goose": {"tamrit": ["goat", "goat_brown"], "*": ["goose"]},
	"goat": {"*": ["goat", "goat_brown"]}, "hen": {"mayari": ["hen", "hen_red", "hen_red", "hen_black"], "*": ["hen", "hen", "rooster"]}, "rooster": {"mayari": ["rooster", "rooster_white"], "*": ["rooster"]},
	"pig": {"*": ["pig", "pig_spot", "pig_black"]}, "piglet": {"*": ["piglet", "piglet_spot"]}, "cat": {"*": ["cat", "cat_grey"]},
}

var world: PostcardWorld
var player: Node3D
var customer: Node3D
var cars: Array[Dictionary] = []
var walkers: Array[Dictionary] = []
var vendors: Array[Dictionary] = []
## Name of the stall the rider is on the way to; its keeper waves them in.
var expected_at := ""

var _rng := RandomNumberGenerator.new()
var _meshes := {}
var _materials := {}
var _table: Dictionary
var _herd: Array[Dictionary] = []
var _clock := 0.0


func setup(level: PostcardWorld, rider: Node3D) -> void:
	world = level
	player = rider
	_rng.seed = hash(world.level_id)
	_table = JSON.parse_string(FileAccess.get_file_as_string("res://assets/cast/cast.json"))
	_spawn_cars()
	_spawn_walkers()
	_spawn_animals()
	_spawn_vendors()
	customer = _actor("customers", "marta", _paint("person"))
	add_child(customer)
	customer.visible = false


## One mesh per character, shared by everybody who looks like that.
func _mesh(file: String, title: String) -> Mesh:
	if not _meshes.has(file):
		var found := {}
		var scene: Node = (load(CAST % file) as PackedScene).instantiate()
		for node: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
			found[String(node.name)] = node.mesh
		scene.free()
		_meshes[file] = found
	return _meshes[file][title]


## Materials are shared too; whatever differs between individuals is an instance uniform.
func _paint(kind: String, title := "", group := "") -> ShaderMaterial:
	var id := kind + title
	if not _materials.has(id):
		var material := ShaderMaterial.new()
		material.shader = load(SHADER % kind)
		material.set_shader_parameter("noise_tex", preload("res://assets/paint/noise.png"))
		if group != "":
			var rig: Dictionary = _table[group][title]
			for key: String in ["front", "back", "radius", "hip"]:
				if rig.has(key):
					material.set_shader_parameter(key, rig[key])
			if rig.has("neck"):
				material.set_shader_parameter("neck", Vector2(rig.neck[0], rig.neck[1]))
				material.set_shader_parameter("tail", Vector2(rig.tail[0], rig.tail[1]))
				material.set_shader_parameter("reach_down", rig.graze)
		_materials[id] = material
	return _materials[id]


func _actor(file: String, title: String, material: Material, size := 1.0, reach := 150.0) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = _mesh(file, title)
	node.material_override = material
	node.scale = Vector3.ONE * size
	node.extra_cull_margin = 0.45
	node.visibility_range_end = reach
	node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	return node


func _curve(points: Array) -> PackedVector3Array:
	var out := PackedVector3Array()
	for i in range(0, points.size(), 3):
		out.append(Vector3(points[i], points[i + 1], points[i + 2]))
	return out


# --------------------------------------------------------------------- cars

func _spawn_cars() -> void:
	var fleet: Array = FLEET[world.level_id]
	if fleet.is_empty():
		return
	for loop: Array in world.data.traffic:
		var path := _curve(loop)
		var count := int(path.size() * 2.0 / float(SPACING[world.level_id]))
		for i in count:
			var kind: String = fleet[_rng.randi() % fleet.size()]
			var rig: Dictionary = _table.motors[kind]
			var body := AnimatableBody3D.new()
			body.sync_to_physics = false
			body.add_to_group("obstacle")
			body.add_to_group("traffic")
			var box := BoxShape3D.new()
			box.size = Vector3(rig.width, 1.6, rig.length)
			var shape := CollisionShape3D.new()
			shape.shape = box
			shape.position.y = 0.85
			body.add_child(shape)
			var model := _actor("motors", kind, _paint("motor", kind, "motors"), 1.0, 190.0)
			var paints: Array = FLEET_PAINTS.get(world.level_id, PAINTS)
			model.set_instance_shader_parameter("paint", Color(String(paints[_rng.randi() % paints.size()])))
			body.add_child(model)
			add_child(body)
			var car := {"body": body, "path": path, "at": float(i) * path.size() / count, "speed": 0.0, "wheel": 0.0, "model": model, "patience": 0.0, "length": float(rig.length), "radius": float(rig.radius), "steer": 0.0}
			cars.append(car)
			_place_car(car, 0.0)


func _path_point(path: PackedVector3Array, at: float) -> Vector3:
	var i := int(floorf(at))
	return path[posmod(i, path.size())].lerp(path[posmod(i + 1, path.size())], at - i)


func _place_car(car: Dictionary, moved: float) -> void:
	var path: PackedVector3Array = car.path
	var here := _path_point(path, car.at)
	var ahead := _path_point(path, car.at + 0.8)
	var behind := _path_point(path, car.at - 0.8)
	var forward := ahead - behind
	if forward.length_squared() > 0.01:
		car.body.global_transform = Transform3D(Basis.looking_at(forward.normalized(), Vector3.UP), (ahead + behind + here) / 3.0 + Vector3(0, 0.02, 0))
	car.wheel = fposmod(car.wheel + moved / car.radius, TAU)
	car.model.set_instance_shader_parameter("phase", car.wheel)


func _drive(delta: float) -> void:
	for car in cars:
		var body: Node3D = car.body
		var forward := -body.global_basis.z
		var bend: Vector3 = (_path_point(car.path, car.at + 4.0) - body.global_position).normalized()
		var target := lerpf(2.4, 7.5, smoothstep(0.80, 0.985, forward.dot(bend)))
		var blocked := false
		var to_rider := player.global_position - body.global_position
		var along := to_rider.dot(forward)
		if along > 0.0 and along < 13.0 and absf(to_rider.dot(body.global_basis.x)) < 2.0 and absf(to_rider.y) < 2.5:
			target = clampf((along - 5.0) * 0.8, 0.0, target)
		elif car.patience > -2.0:
			for other in cars:
				if other == car:
					continue
				var gap: Vector3 = other.body.global_position - body.global_position
				if absf(gap.x) > 12.0 or absf(gap.z) > 12.0:
					continue
				var front := gap.dot(forward)
				if front > 0.0 and front < 5.0 + (car.length + other.length) * 0.5 and absf(gap.dot(body.global_basis.x)) < 1.7:
					blocked = true
					target = 0.0
					break
		# Deadlock freedom: a car that has waited too long briefly ignores other cars.
		if blocked:
			car.patience += delta
			if car.patience > 4.0:
				car.patience = -4.5
		else:
			car.patience = move_toward(car.patience, 0.0, delta)
		var braking: bool = target < car.speed - 0.3
		car.speed = move_toward(car.speed, target, delta * (9.0 if braking else 2.6))
		var moved: float = car.speed * delta
		car.at = fposmod(car.at + moved * 0.5, float(car.path.size()))
		_place_car(car, moved)
		car.model.set_instance_shader_parameter("braking", 1.0 if braking or car.speed < 0.1 else 0.0)
		car.steer = lerpf(car.steer, clampf(-bend.dot(body.global_basis.x) * 1.1, -0.55, 0.55), 1.0 - exp(-5.0 * delta))
		car.model.set_instance_shader_parameter("steer", car.steer)


# ------------------------------------------------------------------- people

func _spawn_walkers() -> void:
	var ways: Array = world.data.footways
	if ways.is_empty():
		return
	var file := "town_" + world.level_id
	var locals: Array = _table.town.keys().filter(func(id: String) -> bool: return id.begins_with(world.level_id + "_"))
	var pets: Array = PETS[world.level_id]
	for i in int(WALKERS[world.level_id]):
		var who: String = locals[i % locals.size()]
		var size: float = float(_table.town[who].scale) * _rng.randf_range(0.97, 1.03)
		var node := _actor(file, who, _paint("person"), size, 130.0)
		node.set_instance_shader_parameter("breath", _rng.randf() * TAU)
		add_child(node)
		var path := _curve(ways[_rng.randi() % ways.size()])
		var walker := {"node": node, "size": size, "path": path, "at": _rng.randf() * (path.size() - 1), "way": 1.0 if _rng.randf() < 0.5 else -1.0,
			"pace": _rng.randf_range(1.0, 1.5), "phase": _rng.randf(), "stride": 0.0, "rest": 0.0, "side": _rng.randf_range(-0.3, 0.3), "gaze": 0.0}
		if i % 11 == 5:
			var breed: String = pets[_rng.randi() % pets.size()]
			walker.pet = _actor("beasts", breed, _paint("beast", breed, "beasts"), 0.95, 80.0)
			walker.pet_hip = float(_table.beasts[breed].hip)
			walker.pet_phase = _rng.randf()
			add_child(walker.pet)
		walkers.append(walker)


func _walk(delta: float) -> void:
	for w in walkers:
		var path: PackedVector3Array = w.path
		var node: Node3D = w.node
		var near: float = node.global_position.distance_squared_to(player.global_position)
		if near > 36000.0:
			continue
		var pace := 0.0
		if w.rest > 0.0:
			w.rest -= delta
		else:
			pace = w.pace
			if _rng.randf() < delta * 0.02:
				w.rest = _rng.randf_range(1.5, 5.0)
		w.at += w.way * pace * delta * 0.5
		if w.at <= 0.0 or w.at >= path.size() - 1.0:
			w.at = clampf(w.at, 0.0, path.size() - 1.001)
			w.way = -w.way
		var i := int(w.at)
		var a := path[i]
		var b := path[mini(i + 1, path.size() - 1)]
		var heading: Vector3 = (b - a) * w.way
		var spot: Vector3 = a.lerp(b, w.at - i) + Vector3(-heading.z, 0, heading.x).normalized() * w.side
		# Step aside for the bike rather than being knocked over.
		var away: Vector3 = (spot - player.global_position) * Vector3(1, 0, 1)
		if away.length() < 2.2:
			spot += away.normalized() * (2.2 - away.length()) * 0.6
		node.global_position = node.global_position.lerp(spot, 1.0 - exp(-8.0 * delta)) if near < 3600.0 and node.global_position != Vector3.ZERO else spot
		if heading.length_squared() > 0.001:
			node.rotation.y = lerp_angle(node.rotation.y, atan2(-heading.x, -heading.z), 1.0 - exp(-7.0 * delta))
		w.phase = fposmod(w.phase + pace * delta / (1.16 * w.size), 1.0)
		w.stride = move_toward(w.stride, 1.0 if pace > 0.0 else 0.0, delta * 5.0)
		# People glance at whoever is ringing past.
		var glance := 0.0
		if near < 90.0:
			var seen := (player.global_position - node.global_position) * node.global_basis.orthonormalized()
			if seen.z < 1.0:
				glance = clampf(atan2(-seen.x, -seen.z), -0.95, 0.95)
		w.gaze = lerpf(w.gaze, glance, 1.0 - exp(-4.0 * delta))
		node.set_instance_shader_parameter("phase", w.phase)
		node.set_instance_shader_parameter("stride", w.stride)
		node.set_instance_shader_parameter("gaze", w.gaze)
		if w.has("pet"):
			var pet: Node3D = w.pet
			var heel: Vector3 = node.global_position + node.global_basis.orthonormalized() * Vector3(0.55, 0, -0.35)
			var trot := heel - pet.global_position
			if trot.length() > 6.0:
				pet.global_position = heel
			pet.global_position = pet.global_position.lerp(heel, 1.0 - exp(-5.0 * delta))
			pet.global_position.y = world.ground_height_at(pet.global_position.x, pet.global_position.z)
			pet.rotation.y = lerp_angle(pet.rotation.y, node.rotation.y, 1.0 - exp(-5.0 * delta))
			w.pet_phase = fposmod(w.pet_phase + pace * delta / (1.2 * w.pet_hip), 1.0)
			pet.set_instance_shader_parameter("phase", w.pet_phase)
			pet.set_instance_shader_parameter("stride", w.stride)
			pet.set_instance_shader_parameter("clock", _clock + w.pace * 20.0)


func _spawn_animals() -> void:
	for a: Array in world.data.animals:
		var species: String = a[0]
		var breeds: Array = [species]
		if BREEDS.has(species):
			breeds = BREEDS[species].get(world.level_id, BREEDS[species]["*"])
		var breed: String = breeds[_rng.randi() % breeds.size()]
		var hip: float = _table.beasts[breed].hip
		var node := _actor("beasts", breed, _paint("beast", breed, "beasts"), _rng.randf_range(0.92, 1.05), 160.0 if hip > 0.5 else 90.0)
		node.position = Vector3(a[1], a[2], a[3])
		node.rotation.y = _rng.randf() * TAU
		node.add_to_group("grazer")
		add_child(node)
		_herd.append({"node": node, "home": node.position, "goal": node.position, "hip": hip, "rest": _rng.randf_range(0.0, 9.0), "phase": _rng.randf(), "stride": 0.0,
			"graze": 0.0, "clock": _rng.randf() * 40.0, "roam": float(a[4]) if a.size() > 4 else (2.4 if hip > 0.5 else 1.5), "eats": breed not in ["cat", "cat_grey", "dog", "camel"]})


## Graze, look up when the bike passes, and now and then stroll a few steps.
func _herd_life(delta: float) -> void:
	for a in _herd:
		var node: Node3D = a.node
		var off := player.global_position - node.global_position
		if off.length_squared() > 12000.0:
			continue
		a.clock += delta
		a.rest -= delta
		var alert := off.length_squared() < 42.0
		var goal: Vector3 = a.goal
		var gap := (goal - node.global_position) * Vector3(1, 0, 1)
		var moving := gap.length() > 0.12
		if not moving and a.rest <= 0.0:
			var roam: float = a.roam
			var spot: Vector3 = a.home + Vector3(_rng.randf_range(-roam, roam), 0, _rng.randf_range(-roam, roam))
			spot.y = world.ground_height_at(spot.x, spot.z)
			if absf(spot.y - a.home.y) < 0.5:
				a.goal = spot
			a.rest = _rng.randf_range(7.0, 20.0)
		var pace := 0.0
		if moving:
			var turn := angle_difference(node.rotation.y, atan2(-gap.x, -gap.z))
			node.rotation.y += clampf(turn, -delta * 1.1, delta * 1.1)
			pace = minf(0.25 + a.hip * 0.6, gap.length() * 1.5) * maxf(0.0, cos(turn))
			var step := -node.global_basis.z.normalized() * pace * delta
			node.position += step
			node.position.y = world.ground_height_at(node.position.x, node.position.z)
		a.stride = move_toward(a.stride, clampf(pace * 4.0, 0.0, 1.0), delta * 2.5)
		a.graze = move_toward(a.graze, 1.0 if a.eats and not moving and not alert and sin(a.clock * 0.23) > -0.35 else 0.0, delta * 0.8)
		a.phase = fposmod(a.phase + pace * delta / (1.2 * a.hip), 1.0)
		node.set_instance_shader_parameter("phase", a.phase)
		node.set_instance_shader_parameter("stride", a.stride)
		node.set_instance_shader_parameter("graze", smoothstep(0.0, 1.0, a.graze))
		node.set_instance_shader_parameter("clock", a.clock)


func _spawn_vendors() -> void:
	for v: Array in world.data.get("vendors", []):
		var node := _actor("vendors", v[0], _paint("person"), float(_table.vendors[v[0]].scale) * 1.04, 110.0)
		node.position = Vector3(v[1], v[2], v[3])
		node.rotation.y = float(v[4]) + PI
		node.set_instance_shader_parameter("breath", _rng.randf() * TAU)
		add_child(node)
		vendors.append({"node": node, "stall": String(v[6]), "hail": 0.0, "gaze": 0.0})
		if v[5] == "cart_ihaw":
			var smoke := _grill_smoke()
			smoke.position = Vector3(v[7], float(v[8]) + 0.95, v[9]) + Basis(Vector3.UP, float(v[4])) * Vector3(-0.35, 0, 0)
			add_child(smoke)


func _grill_smoke() -> GPUParticles3D:
	var smoke := GPUParticles3D.new()
	smoke.amount = 18
	smoke.lifetime = 3.2
	smoke.preprocess = 3.0
	smoke.visibility_range_end = 70.0
	smoke.visibility_aabb = AABB(Vector3(-2, -0.5, -2), Vector3(4, 5, 4))
	var drift := ParticleProcessMaterial.new()
	drift.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	drift.emission_box_extents = Vector3(0.4, 0.02, 0.15)
	drift.direction = Vector3(0.25, 1, 0.1)
	drift.spread = 9.0
	drift.initial_velocity_min = 0.45
	drift.initial_velocity_max = 0.8
	drift.gravity = Vector3(0.10, 0.05, 0.04)
	drift.scale_min = 0.5
	drift.scale_max = 1.0
	var grow := Curve.new()
	grow.add_point(Vector2(0, 0.25))
	grow.add_point(Vector2(1, 1))
	drift.scale_curve = CurveTexture.new()
	(drift.scale_curve as CurveTexture).curve = grow
	var fade := Gradient.new()
	fade.offsets = [0.0, 0.2, 1.0]
	fade.colors = [Color(1, 1, 1, 0), Color(1, 1, 1, 0.30), Color(1, 1, 1, 0)]
	drift.color_ramp = GradientTexture1D.new()
	(drift.color_ramp as GradientTexture1D).gradient = fade
	smoke.process_material = drift
	var puff := QuadMesh.new()
	puff.size = Vector2(0.75, 0.75)
	var soft := GradientTexture2D.new()
	soft.fill = GradientTexture2D.FILL_RADIAL
	soft.fill_from = Vector2(0.5, 0.5)
	soft.fill_to = Vector2(0.5, 0.0)
	soft.gradient = Gradient.new()
	soft.gradient.colors = [Color.WHITE, Color(1, 1, 1, 0)]
	var paint := StandardMaterial3D.new()
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	paint.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	paint.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	paint.vertex_color_use_as_albedo = true
	paint.albedo_color = Color("eef0f2")
	paint.albedo_texture = soft
	puff.material = paint
	smoke.draw_pass_1 = puff
	smoke.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return smoke


## Vendors look up as the bike comes by, and wave when it is coming for them.
func _tend_stalls(delta: float) -> void:
	for v in vendors:
		var node: Node3D = v.node
		var seen := (player.global_position - node.global_position) * node.global_basis.orthonormalized()
		var near := seen.length()
		if near > 60.0:
			continue
		var called: bool = not expected_at.is_empty() and v.stall == expected_at
		v.hail = move_toward(v.hail, 1.0 if called and near < 26.0 else 0.0, delta * 3.0)
		v.gaze = lerpf(v.gaze, clampf(atan2(-seen.x, -seen.z), -0.9, 0.9) if near < 14.0 and seen.z < 1.0 else 0.0, 1.0 - exp(-4.0 * delta))
		node.set_instance_shader_parameter("wave", smoothstep(0.0, 1.0, v.hail))
		node.set_instance_shader_parameter("gaze", v.gaze)


## The customer steps outside when their parcel is on its way.
func show_customer(at: Vector3, yaw: float, who: String) -> void:
	if is_instance_valid(customer):
		customer.queue_free()
	if not _table.customers.has(who):
		who = "marta"
	customer = _actor("customers", who, _paint("person"), float(_table.customers[who].scale) * 1.04)
	customer.position = at
	customer.rotation.y = yaw
	add_child(customer)


## By id, because the next order may already have called somebody else outside.
func dismiss_customer(id: int) -> void:
	if is_instance_valid(customer) and customer.get_instance_id() == id:
		customer.visible = false


func _physics_process(delta: float) -> void:
	if world == null:
		return
	_clock += delta
	_drive(delta)
	_walk(delta)
	_herd_life(delta)
	_tend_stalls(delta)
	if is_instance_valid(customer) and customer.visible:
		var seen := (player.global_position - customer.global_position) * customer.global_basis.orthonormalized()
		var hail := 1.0 if seen.length() < 26.0 else 0.0
		customer.set_meta("hail", move_toward(float(customer.get_meta("hail", 0.0)), hail, delta * 3.0))
		customer.set_instance_shader_parameter("wave", smoothstep(0.0, 1.0, float(customer.get_meta("hail"))))
		customer.set_instance_shader_parameter("gaze", clampf(atan2(-seen.x, -seen.z), -0.9, 0.9) if seen.z < 1.0 else 0.0)
