extends SceneTree
## Builds one postcard, checks its stops, then rides real bike physics to every stop.
##   godot --headless --path game --script res://tests/postcard_level_smoke.gd -- --level porto [--quick]

const Catalog := preload("res://src/postcard/catalog.gd")
const Order := preload("res://src/core/delivery_order.gd")

var failures := 0
var ride: PostcardRide
var id := "porto"


func _initialize() -> void:
	_run.call_deferred()


func _expect(ok: bool, message: String) -> void:
	if not ok:
		failures += 1
		push_error("%s: %s" % [id, message])


func _run() -> void:
	var a := OS.get_cmdline_user_args()
	if "--level" in a:
		id = a[a.find("--level") + 1]
	Catalog.next_level = id
	ride = load("res://scenes/postcard_ride.tscn").instantiate() as PostcardRide
	if ride == null:
		push_error("The ride scene did not compile.")
		quit(1)
		return
	root.add_child(ride)
	if not ride.is_ready:
		await ride.ready_to_ride
	ride.order_service.automatic_generation = false
	ride.order_service.offers.clear()
	for i in 4:
		await physics_frame
	await _check_stops()
	await _check_loop()
	_check_grace()
	await _check_rescue()
	await _check_traffic()
	if not "--quick" in a:
		await _ride_everywhere()
	ride.queue_free()
	await process_frame
	if failures == 0:
		print("Postcard %s passed." % id)
	quit(1 if failures else 0)


func _check_stops() -> void:
	var space := ride.get_world_3d().direct_space_state
	var stops := ride.world.pickup_locations() + ride.world.dropoff_locations()
	_expect(ride.world.pickup_locations().size() >= 5 and ride.world.dropoff_locations().size() >= 8, "needs enough shops and addresses")
	var start := ride.world.start_transform().origin
	for stop in stops:
		var p: Vector3 = stop.position
		var path := ride.world.route(start, p)
		_expect(path.size() > 1 and path[-1].distance_to(p) < 6.0, "no road to %s" % stop.name)
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(p + Vector3.UP * 3.0, p + Vector3.DOWN * 3.0))
		_expect(not hit.is_empty() and absf(hit.position.y - p.y) < 0.6, "%s is not standing on solid ground" % stop.name)


func _check_loop() -> void:
	var before: int = ride.economy_service.deliveries
	for i in 3:
		var order = ride.order_service.create_offer()
		_expect(order != null and order.estimate_seconds >= 55.0, "should offer an order")
		ride.multiplayer_service.request_accept_order()
		ride.player.global_position = order.pickup_position
		await process_frame
		await process_frame
		_expect(order.state == Order.State.TO_DROPOFF, "reaching the shop should collect the parcel")
		_expect(ride.cockpit.loaded and ride.life.customer.visible, "the parcel and the customer should be visible")
		ride.player.global_position = order.dropoff_position
		await process_frame
		await process_frame
		_expect(ride.get_active_order() == null and not ride.cockpit.loaded, "reaching the customer should finish the order")
	_expect(ride.economy_service.deliveries == before + 3, "three deliveries should be paid")


## Coyote time: passing five metres away counts once the rider moves off; nine does not.
func _check_grace() -> void:
	for pass_by in [[9.0, false], [5.0, true]]:
		var order = ride.order_service.create_offer()
		ride.multiplayer_service.request_accept_order()
		for distance: float in [14.0, pass_by[0], pass_by[0] + 2.0]:
			ride.player.global_position = order.pickup_position + Vector3(distance, 0, 0)
			ride._update_delivery_loop(0.016)
		_expect((order.state == Order.State.TO_DROPOFF) == pass_by[1], "a %d m pass should %scount" % [int(pass_by[0]), "" if pass_by[1] else "not "])
		if order.state == Order.State.TO_PICKUP:
			ride.order_service.mark_pickup_reached()
		ride.order_service.complete_active_order(0)


func _check_rescue() -> void:
	ride.player.global_position = Vector3(270, 3, 270)
	ride._keep_dry()
	var p: Vector3 = ride.player.global_position
	_expect(maxf(absf(p.x), absf(p.z)) < 250.0, "leaving the map should put the rider back on a road")
	await process_frame


func _flat(a: Vector3, b: Vector3) -> float:
	return Vector2(a.x - b.x, a.z - b.z).length()


func _touching() -> String:
	var out: Array[String] = []
	for i in ride.player.get_slide_collision_count():
		var hit = ride.player.get_slide_collision(i)
		var body: CollisionObject3D = hit.get_collider()
		var owner_id := body.shape_find_owner(hit.get_collider_shape_index())
		var shape := body.shape_owner_get_shape(owner_id, 0)
		var centre := (body.global_transform * body.shape_owner_get_transform(owner_id)).origin
		var n: Vector3 = hit.get_normal()
		if n.y < 0.75:
			out.append("%s %s at %s n(%.1f %.1f %.1f)" % [body.name, shape.size if shape is BoxShape3D else shape.get_class(), centre.snappedf(0.1), n.x, n.y, n.z])
	return "; ".join(out)


## Liveness: over two simulated minutes no car may sit still for good.
func _check_traffic() -> void:
	ride.player.global_position = Vector3(0, 400, 0)
	ride.player.set_physics_process(false)
	var travelled := PackedFloat32Array()
	travelled.resize(ride.life.cars.size())
	for minute in 2:
		travelled.fill(0.0)
		for step in 1800:
			ride.life._drive(1.0 / 30.0)
			for i in travelled.size():
				travelled[i] += ride.life.cars[i].speed / 30.0
		for i in travelled.size():
			_expect(travelled[i] > 40.0, "car %d only moved %.0f m in a minute" % [i, travelled[i]])
	print("%s: %d cars kept moving" % [id, travelled.size()])
	await physics_frame


## A simple autopilot: aim at a point on the route ahead, slow for bends.
func _ride_everywhere() -> void:
	ride.life.process_mode = Node.PROCESS_MODE_DISABLED
	for body in get_nodes_in_group("traffic"):
		body.queue_free()
	ride.player.velocity = Vector3.ZERO
	Engine.physics_ticks_per_second = 1500
	Engine.max_physics_steps_per_frame = 200
	Engine.time_scale = 25.0
	var start := ride.world.start_transform()
	ride.player.global_transform = start.translated(Vector3.UP * 0.2)
	ride.player.set_physics_process(true)
	var worst := 0
	var rescues := 0
	for stop in ride.world.pickup_locations() + ride.world.dropoff_locations():
		var path := ride.world.route(ride.player.global_position, stop.position)
		var at := 0
		var stuck := 0.0
		var last: Vector3 = ride.player.global_position
		var ticks := 0
		while at < path.size() - 1 or ride.player.global_position.distance_to(stop.position) > 6.0:
			await physics_frame
			ticks += 1
			var here: Vector3 = ride.player.global_position
			# Reaching a waypoint, or being closer to a later one, both count as progress.
			while at < path.size() - 1 and _flat(path[at], here) < 2.6:
				at += 1
			for ahead in range(at + 1, mini(at + 4, path.size())):
				if _flat(path[ahead], here) < minf(3.4, _flat(path[at], here)):
					at = ahead
			var goal: Vector3 = path[at] if at < path.size() - 1 else stop.position
			var local: Vector3 = ride.player.global_transform.affine_inverse() * goal
			var angle := atan2(local.x, -local.z)
			var beyond: Vector3 = ride.player.global_transform.affine_inverse() * path[mini(at + 5, path.size() - 1)]
			var bend := maxf(absf(angle), absf(atan2(beyond.x, -beyond.z)))
			_steer(clampf(angle * 2.4, -1.0, 1.0), 28.0 if bend < 0.35 else 7.0)
			if ticks % 60 == 0:
				stuck = stuck + 1.0 if here.distance_to(last) < 0.35 else 0.0
				last = here
				if here.y < ride.world.water_level - 0.4:
					stuck = 99.0
			if stuck == 5.0:  # what a player would do: press "back to road"
				rescues += 1
				stuck = 5.5
				print("  rescue at (%.1f, %.1f) towards (%.1f, %.1f): %s" % [here.x, here.z, goal.x, goal.z, _touching()])
				ride.player.reset_ride()
				path = ride.world.route(ride.player.global_position, stop.position)
				at = 0
			if stuck > 16.0 or ticks > 14000:
				_expect(false, "the bike got stuck on the way to %s at (%.1f, %.1f, %.1f), aiming at (%.1f, %.1f), touching %s" % [stop.name, here.x, here.y, here.z, goal.x, goal.z, _touching()])
				ride.player.global_position = stop.position + Vector3.UP * 0.3
				break
		worst = maxi(worst, ticks)
	_steer(0.0, 0.0)
	Engine.time_scale = 1.0
	_expect(rescues <= 2, "the autopilot needed %d rescues" % rescues)
	print("%s: rode to every stop, longest leg %d s, %d rescues" % [id, worst / 60, rescues])


func _steer(turn: float, target_kph: float) -> void:
	Input.action_press("bike_steer_right", maxf(turn, 0.0))
	Input.action_press("bike_steer_left", maxf(-turn, 0.0))
	if ride.player.get_speed_kph() < target_kph:
		Input.action_press("bike_pedal")
	else:
		Input.action_release("bike_pedal")
	if ride.player.get_speed_kph() > target_kph + 4.0:
		Input.action_press("bike_brake")
	else:
		Input.action_release("bike_brake")
