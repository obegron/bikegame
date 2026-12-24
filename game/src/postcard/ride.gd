extends DeliveryGame
class_name PostcardRide
## The delivery loop inside a painted world: accept, collect, deliver, get paid.

const Catalog := preload("res://src/postcard/catalog.gd")
const HANDOFF := 4.0
## Coyote time for couriers: a stop clipped by up to this much still counts,
## as long as the rider actually went past it.
const HANDOFF_GRACE := 6.0
const CHEVRONS := 16

signal ready_to_ride

var is_ready := false
var world: PostcardWorld
var route_ahead := PackedVector3Array()

var _pillar: MeshInstance3D
var _rings: Array[MeshInstance3D] = []
var _chevrons: MultiMeshInstance3D
var _route_timer := 0.0
var _safe_timer := 0.0
var _closest := INF
var _closest_target := Vector3.INF
var _hitstops := 0

@onready var mood: PostcardMood = $Mood
@onready var life: PostcardLife = $Life
@onready var sound = $Sound
@onready var hud = $Hud
@onready var cockpit = $Player/Camera3D/BikeCockpit


func _ready() -> void:
	world = city
	var arguments := OS.get_cmdline_user_args()
	if "--level" in arguments:
		Catalog.next_level = arguments[arguments.find("--level") + 1]
	set_process(false)
	$Services.process_mode = Node.PROCESS_MODE_DISABLED
	player.process_mode = Node.PROCESS_MODE_DISABLED
	hud.show_loading(Catalog.next_level)
	world.progress.connect(hud.set_loading)
	await world.build(Catalog.next_level)
	var start := world.start_transform()
	player.global_transform = start.translated(Vector3.UP * 0.12)
	player.set_reset_transform_to_current()
	world_clock.day_duration_seconds = 2400.0
	world_clock.set_hour(float(world.data.hour))
	mood.setup(world, world_clock, player.get_node("Camera3D"))
	life.setup(world, player)
	sound.setup(world.theme, world.level_id, player)
	order_service.world_clock = world_clock
	order_service.distance_provider = world.route_length
	order_service.configure_locations(world.pickup_locations(), world.dropoff_locations())
	order_service.configure_customers(_customers())
	order_service.order_offered.connect(_on_order_offered)
	order_service.order_accepted.connect(_on_order_accepted)
	order_service.order_declined.connect(_on_order_changed)
	order_service.order_expired.connect(_on_order_changed)
	order_service.order_stage_changed.connect(_on_stage_changed)
	order_service.order_completed.connect(_on_order_completed)
	progression_service.bind_economy(economy_service)
	progression_service.achievement_unlocked.connect(_on_achievement_unlocked)
	player.apply_bike_style(progression_service.current_cosmetic)
	player.obstacle_hit.connect(_on_bump)
	_objective_marker = _create_objective_marker()
	_create_chevrons()
	_last_player_position = player.global_position
	$Services.process_mode = Node.PROCESS_MODE_INHERIT
	player.process_mode = Node.PROCESS_MODE_INHERIT
	set_process(true)
	is_ready = true
	ready_to_ride.emit()
	hud.begin()


## Customers with a home on another map get a regular address here.
func _customers() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for profile in CustomerCatalog.get_order_profiles():
		profile.erase("dropoff_name")
		out.append(profile)
	return out


func _process(delta: float) -> void:
	super(delta)
	var order = get_active_order()
	cockpit.set_loaded(order != null and order.state == DeliveryOrderType.State.TO_DROPOFF)
	player._headlight.visible = mood.night > 0.35
	_route_timer -= delta
	if _route_timer <= 0.0:
		_route_timer = 0.12
		_update_route()
	_safe_timer -= delta
	if _safe_timer <= 0.0:
		_safe_timer = 0.4
		_keep_dry()


func _update_delivery_loop(delta: float) -> void:
	super(delta)
	var order = get_active_order()
	if order == null or not multiplayer_service.is_server_authority():
		_closest = INF
		return
	var target: Vector3 = order.get_objective_position()
	if target != _closest_target:
		_closest_target = target
		_closest = INF
	var actor: Dictionary = multiplayer_service.get_delivery_actor(target)
	var distance := float(actor.distance)
	_closest = minf(_closest, distance)
	if _closest <= HANDOFF_GRACE and distance > _closest + 0.4:
		_closest = INF
		if order.state == DeliveryOrderType.State.TO_PICKUP:
			order_service.mark_pickup_reached()
		else:
			order_service.complete_active_order(int(actor.collisions) - _collisions_at_accept)


func objective() -> Dictionary:
	var order = get_active_order()
	if order != null:
		return {"position": order.get_objective_position(), "dropoff": order.state == DeliveryOrderType.State.TO_DROPOFF, "accepted": true}
	var offers := get_offers()
	if offers.is_empty():
		return {}
	return {"position": offers[0].pickup_position, "dropoff": false, "accepted": false}


func get_objective_distance() -> float:
	var total := 0.0
	for i in range(1, route_ahead.size()):
		total += route_ahead[i].distance_to(route_ahead[i - 1])
	return total


# ------------------------------------------------------------------ feedback

func _on_order_offered(order) -> void:
	sound.play("offer", -12.0)
	_on_order_changed(order)


func _on_order_accepted(order) -> void:
	super(order)
	sound.play("accept", -9.0)
	life.expected_at = String(order.pickup_name)
	_route_timer = 0.0


func _on_stage_changed(order) -> void:
	var loaded: bool = order.state == DeliveryOrderType.State.TO_DROPOFF
	_route_timer = 0.0
	if loaded:
		life.expected_at = ""
		sound.play("pickup", -5.0)
		_impact(0.05, Catalog.GOLD)
		for stop: Dictionary in world.data.dropoffs:
			if String(stop.name) == String(order.dropoff_name):
				life.show_customer(Vector3(stop.person[0], stop.person[1], stop.person[2]), float(stop.yaw) + PI, order.customer_id)
	_on_order_changed(order)


func _on_order_completed(order, outcome: Dictionary) -> void:
	super(order, outcome)
	sound.play("deliver", -4.0)
	_impact(0.09, Catalog.MINT)
	get_tree().create_timer(5.0).timeout.connect(life.dismiss_customer.bind(life.customer.get_instance_id()))


func _on_achievement_unlocked(id: String, title: String) -> void:
	super(id, title)
	sound.play("badge", -8.0)


func _on_bump(_total: int) -> void:
	sound.play("bump", -5.0)
	_impact(0.07, Catalog.CORAL)


## Hitstop plus one impact frame. Skipped in shared sessions, where time is not ours to stop.
func _impact(seconds: float, color: Color) -> void:
	hud.impact(color)
	if not multiplayer_service.is_offline() or DisplayServer.get_name() == "headless":
		return
	_hitstops += 1
	var mine := _hitstops
	Engine.time_scale = 0.05
	await get_tree().create_timer(seconds, true, false, true).timeout
	# Only the newest freeze may restart the clock, so overlapping ones cannot strand it.
	if mine == _hitstops:
		Engine.time_scale = 1.0


func _exit_tree() -> void:
	Engine.time_scale = 1.0


## Riders who leave the map or meet the sea are set back on the nearest road.
func _keep_dry() -> void:
	var p: Vector3 = player.global_position
	var ground := world.ground_height_at(p.x, p.z)
	var wet: bool = p.y < world.water_level + 0.15 and ground < world.water_level
	if wet or maxf(absf(p.x), absf(p.z)) > 250.0:
		player.reset_ride()
		hud.toast("Back on the road")
		_last_player_position = player.global_position
		return
	var road := world.nearest_road_transform(p, -player.global_basis.z)
	if road.origin.distance_to(p) < 12.0:
		player.set_reset_transform(road.translated(Vector3.UP * 0.15))


# ----------------------------------------------------------------- wayfinding

func _update_route() -> void:
	var goal := objective()
	if goal.is_empty():
		route_ahead = PackedVector3Array()
		_chevrons.visible = false
		return
	route_ahead = world.route(player.global_position, goal.position)
	route_ahead.append(goal.position)
	var here: Vector3 = player.global_position
	var mm := _chevrons.multimesh
	var shown := 0
	var walked := 0.0
	var next := 9.0
	for i in range(1, route_ahead.size()):
		var a := route_ahead[i - 1]
		var b := route_ahead[i]
		walked += a.distance_to(b)
		if walked >= next and shown < CHEVRONS:
			next += 5.0
			var d := b - a
			if d.length_squared() < 0.01 or b.distance_to(goal.position) < 5.0:
				continue
			mm.set_instance_transform(shown, Transform3D(Basis.looking_at(d.normalized(), Vector3.UP), b + Vector3.UP * 0.09))
			mm.set_instance_color(shown, Color(1, 1, 1, clampf(1.0 - b.distance_to(here) / 85.0, 0.0, 1.0) * smoothstep(5.0, 11.0, b.distance_to(here))))
			shown += 1
	mm.visible_instance_count = shown
	_chevrons.visible = shown > 0
	(_chevrons.material_override as ShaderMaterial).set_shader_parameter("tint", Catalog.MINT.lightened(0.25) if goal.dropoff else Color("ffb52e"))


func _create_chevrons() -> void:
	var mesh := ArrayMesh.new()
	var v := PackedVector3Array([
		Vector3(0, 0, -0.80), Vector3(0.85, 0, 0.05), Vector3(0.85, 0, 0.75), Vector3(0, 0, -0.10), Vector3(-0.85, 0, 0.75), Vector3(-0.85, 0, 0.05),
	])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = v
	arrays[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 1, 2, 0, 2, 3, 0, 3, 4, 0, 4, 5])
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.mesh = mesh
	mm.instance_count = CHEVRONS
	_chevrons = MultiMeshInstance3D.new()
	_chevrons.multimesh = mm
	_chevrons.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var material := ShaderMaterial.new()
	material.shader = load("res://assets/shaders/paint/chevron.gdshader")
	_chevrons.material_override = material
	add_child(_chevrons)


func _create_pickup_signs(_locations: Array[Dictionary]) -> void:
	pass


func _create_objective_marker() -> Node3D:
	var marker := Node3D.new()
	marker.name = "ObjectiveMarker"
	marker.visible = false
	var column := CylinderMesh.new()
	column.top_radius = 1.5
	column.bottom_radius = 1.5
	column.height = 26.0
	column.radial_segments = 28
	column.cap_top = false
	column.cap_bottom = false
	_pillar = MeshInstance3D.new()
	_pillar.mesh = column
	_pillar.position.y = 13.0
	var glow := ShaderMaterial.new()
	glow.shader = load("res://assets/shaders/paint/beacon.gdshader")
	_pillar.material_override = glow
	marker.add_child(_pillar)
	for i in 2:
		var torus := TorusMesh.new()
		torus.outer_radius = 1.65
		torus.inner_radius = 1.5
		torus.ring_segments = 6
		torus.rings = 40
		var ring := MeshInstance3D.new()
		ring.mesh = torus
		ring.material_override = _beacon_paint
		_rings.append(ring)
		marker.add_child(ring)
	_beacon_paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_pointer = _rings[0]
	for node: GeometryInstance3D in [_pillar, _rings[0], _rings[1]]:
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(marker)
	return marker


func _update_beacon(target: Vector3, delta: float, dropoff: bool) -> void:
	_objective_marker.visible = true
	_objective_marker.global_position = target
	_pulse_time += delta
	var color := Catalog.MINT.lightened(0.2) if dropoff else Color("ffc85a")
	_beacon_paint.albedo_color = color
	(_pillar.material_override as ShaderMaterial).set_shader_parameter("tint", color)
	for i in _rings.size():
		var t := fposmod(_pulse_time * 0.55 + i * 0.5, 1.0)
		_rings[i].position.y = 0.12 + t * 1.5
		_rings[i].scale = Vector3.ONE * (1.0 - t * 0.55)
