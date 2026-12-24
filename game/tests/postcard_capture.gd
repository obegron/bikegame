extends SceneTree
## Renders rider's-eye views.  godot --path game --script res://tests/postcard_capture.gd -- --level porto --out DIR [--hour H] [--quality Q] [--views a,b]
## Views near:car3, near:walker5 and near:herd0 follow one of the locals.
## A view is start, road stops p0.. / d0.. (looking along the street), or cam:x,y,z,tx,ty,tz.

func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var a := OS.get_cmdline_user_args()
	var i := a.find("--" + name)
	return a[i + 1] if i >= 0 else fallback


func _run() -> void:
	var id := _arg("level", "porto")
	var out := _arg("out", "/tmp")
	root.size = Vector2i(1280, 720)
	var clock := WorldClock.new()
	clock.running = false
	root.add_child(clock)
	var world := PostcardWorld.new()
	root.add_child(world)
	var t0 := Time.get_ticks_msec()
	await world.build(id)
	var built := Time.get_ticks_msec() - t0
	clock.set_hour(float(_arg("hour", str(world.data.hour))))
	var camera := Camera3D.new()
	camera.fov = 72
	camera.near = 0.08
	camera.far = 5000
	root.add_child(camera)
	var mood := PostcardMood.new()
	root.add_child(mood)
	mood.quality = int(_arg("quality", "2"))
	mood.setup(world, clock, camera)
	camera.make_current()
	var life := PostcardLife.new()
	root.add_child(life)
	life.setup(world, camera)
	for view in _arg("views", "start,p0,p2,d1,d4,d6").split(";" if ";" in _arg("views", "") else ","):
		var behind := -1.0 if view.ends_with("~") else 1.0  # near:car0~ looks from behind
		view = view.trim_suffix("~")
		if view.begins_with("near:"):
			var kind := view.trim_prefix("near:").rstrip("0123456789")
			var list: Array = {"car": life.cars, "walker": life.walkers, "herd": life._herd, "vendor": life.vendors}[kind]
			var entry: Dictionary = list[int(view.trim_prefix("near:" + kind)) % list.size()]
			var subject: Node3D = entry.get("body", entry.get("node"))
			var tall: float = {"car": 1.6, "walker": 1.7, "vendor": 1.7, "herd": float(entry.get("hip", 1.0)) * 1.9}[kind]
			for i in 25:
				camera.global_position = subject.global_position + subject.global_basis.orthonormalized() * Vector3(tall * (-0.2 if kind == "vendor" else 1.1), 0, -tall * 2.4 * behind) + Vector3.UP * maxf(tall * 0.8, 0.5)
				camera.look_at(subject.global_position + Vector3.UP * tall * 0.45)
				await process_frame
		elif view.begins_with("cam:"):
			var c := view.trim_prefix("cam:").split("/")
			camera.global_position = Vector3(float(c[0]), float(c[1]), float(c[2]))
			camera.look_at(Vector3(float(c[3]), float(c[4]), float(c[5])))
		else:
			var t := world.start_transform()
			if view != "start":
				var list: Array = world.data.pickups if view.begins_with("p") else world.data.dropoffs
				var p: Array = list[int(view.substr(1)) % list.size()].position
				t = world.nearest_road_transform(Vector3(p[0], p[1], p[2]), Vector3.FORWARD if int(view.substr(1)) % 2 else Vector3.LEFT)
				t.origin += t.basis.z * 9.0
				t.origin.y = maxf(t.origin.y, world.ground_height_at(t.origin.x, t.origin.z))
			camera.global_transform = t
			camera.global_position.y += 1.6
			camera.rotate_object_local(Vector3.RIGHT, -0.04)
		mood.place_lamps()
		for i in (40 if not view.begins_with("near:") else 3):
			await process_frame
		var title := "cam" + str(hash(view) % 1000) if view.begins_with("cam") else view.trim_prefix("near:").left(9).replace(":", "_").replace("/", "_")
		root.get_texture().get_image().save_png("%s/%s_%s%s.png" % [out, id, title, "" if behind > 0.0 else "_rear"])
	var t1 := Time.get_ticks_usec()
	for i in 60:
		await process_frame
	print("%s built %d ms, %.2f ms/frame, %d draws, %d kprims" % [id, built, (Time.get_ticks_usec() - t1) / 60000.0, Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME), Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME) / 1000.0])
	quit()
