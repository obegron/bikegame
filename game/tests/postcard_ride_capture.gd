extends SceneTree
## Plays the real ride scene and photographs the loop: riding, offer, carrying, paid.
##   godot --path game --script res://tests/postcard_ride_capture.gd -- --level porto --out DIR [--only a,b] [--pickup NAME]

var out := "/tmp"
var id := "porto"
var only := ""


func _initialize() -> void:
	_run.call_deferred()


func _shot(name: String, frames := 45) -> void:
	for i in frames:
		await process_frame
	root.get_texture().get_image().save_png("%s/%s_%s.png" % [out, id, name])


func _run() -> void:
	var a := OS.get_cmdline_user_args()
	if "--out" in a:
		out = a[a.find("--out") + 1]
	if "--level" in a:
		id = a[a.find("--level") + 1]
	if "--only" in a:
		only = a[a.find("--only") + 1]
	root.size = Vector2i(1280, 720)
	if "menu" in only:
		var menu = load("res://scenes/postcard_menu.tscn").instantiate()
		root.add_child(menu)
		await _shot("menu")
		quit()
		return
	var ride = load("res://scenes/postcard_ride.tscn").instantiate()
	if not ride is PostcardRide:
		push_error("The ride scene did not compile.")
		quit(1)
		return
	root.add_child(ride)
	await process_frame
	if "loading" in only:
		await _shot("loading", 1)
	if not ride.is_ready:
		await ride.ready_to_ride
	ride.world_clock.running = false
	ride.order_service.automatic_generation = false
	ride.order_service.offers.clear()
	await _shot("open", 60)
	if "--pickup" in a:
		var wanted: String = a[a.find("--pickup") + 1]
		ride.order_service.configure_locations(ride.world.pickup_locations().filter(func(p: Dictionary) -> bool: return wanted in p.name), ride.world.dropoff_locations())
	var order = ride.order_service.create_offer()
	var here: Vector3 = ride.player.global_position
	var way: PackedVector3Array = ride.world.route(here, order.pickup_position)
	if way.size() > 4:
		ride.player.global_transform = Transform3D(Basis.looking_at((way[4] - way[1]) * Vector3(1, 0, 1), Vector3.UP), way[1] + Vector3.UP * 0.15)
	Input.action_press("bike_pedal")
	await _shot("offer", 34)
	Input.action_release("bike_pedal")
	ride.multiplayer_service.request_accept_order()
	var near: Transform3D = ride.world.nearest_road_transform(order.pickup_position, Vector3.FORWARD)
	near.origin -= near.basis.z * -13.0
	near.origin.y = ride.world.ground_height_at(near.origin.x, near.origin.z) + 0.3
	ride.player.global_transform = near
	await _shot("collect")
	ride.player.global_position = order.pickup_position + Vector3.UP * 0.2
	await process_frame
	await process_frame
	near = ride.world.nearest_road_transform(order.dropoff_position, Vector3.FORWARD)
	near.origin += near.basis.z * 10.0
	near.origin.y = ride.world.ground_height_at(near.origin.x, near.origin.z) + 0.3
	ride.player.global_transform = near
	await _shot("carry", 60)
	ride.player.global_position = order.dropoff_position + Vector3.UP * 0.2
	await _shot("paid", 40)
	if "pause" in only:
		ride.get_node("Pause").open()
		await _shot("pause", 10)
		paused = false
	print("%s ride captured, order done: %s, time scale %.2f, parcel shown: %s" % [id, ride.order_service.active_order == null, Engine.time_scale, ride.cockpit.parcel.visible])
	quit()
