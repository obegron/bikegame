extends SceneTree
## Rack -> ride -> pause -> rack, through the real scene changes.

const Catalog := preload("res://src/postcard/catalog.gd")


func _initialize() -> void:
	_run.call_deferred()


func _expect(ok: bool, message: String) -> void:
	if not ok:
		push_error(message)
		quit(1)


func _wait_for(found: Callable) -> void:
	for i in 1200:
		if found.call():
			return
		await process_frame
	_expect(false, "a scene change never finished")


func _run() -> void:
	change_scene_to_file(ProjectSettings.get_setting("application/run/main_scene"))
	await _wait_for(func() -> bool: return current_scene != null)
	for id: String in ["tamrit", "nordlys"]:
		current_scene.start(id)
		await _wait_for(func() -> bool: return current_scene is PostcardRide and current_scene.is_ready)
		var ride := current_scene as PostcardRide
		_expect(ride.world.level_id == id, "the chosen postcard should open")
		var pause := ride.get_node("Pause")
		pause.open()
		_expect(paused, "the pause menu should stop the ride")
		for quality in 4:
			pause.quality_choice = quality
			pause._apply_quality()
		pause.quality_choice = 0
		pause._leave()
		await _wait_for(func() -> bool: return current_scene != null and not current_scene is PostcardRide)
		_expect(not paused and is_equal_approx(Engine.time_scale, 1.0), "leaving should restore time")
		_expect(current_scene.cards.size() == 8, "leaving should return to the rack")
	print("Postcard flow smoke test passed.")
	quit()
