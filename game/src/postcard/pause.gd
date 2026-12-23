extends CanvasLayer
## Pause: comfort, sound, picture quality, controls and shared rides.

const Catalog := preload("res://src/postcard/catalog.gd")
const Hud := preload("res://src/postcard/hud.gd")
const SETTINGS := "user://settings.cfg"
const QUALITY := ["Automatic", "Light", "Balanced", "Full"]
const ACTIONS := {
	"bike_pedal": "Pedal", "bike_brake": "Brake", "bike_steer_left": "Steer left", "bike_steer_right": "Steer right",
	"bike_accept": "Accept", "bike_decline": "Pass", "bike_reset": "Back to road",
}

@onready var ride = get_parent()

var quality_choice := 0

var _overlay := Control.new()
var _resume: Button
var _keys := {}
var _waiting := &""
var _status: Label
var _network: Label
var _volume := 0.8
var _slow := 0.0


func _ready() -> void:
	layer = 20
	process_mode = Node.PROCESS_MODE_ALWAYS
	_overlay.set_anchors_preset(Control.PRESET_FULL_RECT)
	_overlay.theme = Catalog.ui_theme()
	_overlay.visible = false
	add_child(_overlay)
	# Children are ready before the ride has looked up its player and services.
	ride.ready.connect(_setup, CONNECT_ONE_SHOT)
	ride.ready_to_ride.connect(_apply_quality)


func _setup() -> void:
	_load()
	_build()


func _load() -> void:
	var config := ConfigFile.new()
	config.load(SETTINGS)
	ride.player.camera_lean_amount = float(config.get_value("comfort", "camera_lean", 0.075))
	_volume = float(config.get_value("audio", "master_volume", 0.8))
	AudioServer.set_bus_volume_db(0, linear_to_db(maxf(_volume, 0.001)))
	ride.get_node("Sound").music_on = bool(config.get_value("audio", "music", true))
	quality_choice = clampi(int(config.get_value("graphics", "quality", 0)), 0, 3)
	for action: StringName in ACTIONS:
		var key := int(config.get_value("controls", action, KEY_NONE))
		if key != KEY_NONE:
			ride.input_adapter.rebind_keyboard_action(action, key as Key)


func _save() -> void:
	var config := ConfigFile.new()
	config.load(SETTINGS)
	config.set_value("comfort", "camera_lean", ride.player.camera_lean_amount)
	config.set_value("audio", "master_volume", _volume)
	config.set_value("audio", "music", ride.sound.music_on)
	config.set_value("graphics", "quality", quality_choice)
	for action: StringName in ACTIONS:
		config.set_value("controls", action, int(ride.input_adapter.get_keyboard_binding(action)))
	config.save(SETTINGS)


func _button(text: String, action: Callable) -> Button:
	var b := Button.new()
	b.text = text
	b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	if action.is_valid():
		b.pressed.connect(action)
	return b


func _slider(box: Node, text: String, low: float, high: float, value: float, changed: Callable) -> void:
	var row := HBoxContainer.new()
	var name_label := Hud.label(text, 17)
	name_label.custom_minimum_size.x = 170
	row.add_child(name_label)
	var s := HSlider.new()
	s.min_value = low
	s.max_value = high
	s.step = (high - low) / 20.0
	s.value = value
	s.custom_minimum_size.y = 28
	s.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	s.value_changed.connect(changed)
	row.add_child(s)
	box.add_child(row)


func _build() -> void:
	var shade := ColorRect.new()
	shade.color = Color(0.13, 0.08, 0.10, 0.55)
	shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	_overlay.add_child(shade)
	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	_overlay.add_child(center)
	var panel := PanelContainer.new()
	panel.add_theme_stylebox_override("panel", Catalog.paper(18))
	panel.custom_minimum_size.x = 620
	center.add_child(panel)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 8)
	panel.add_child(box)
	box.add_child(Hud.label("Taking a breather", 40, Catalog.INK, true))
	var top := HBoxContainer.new()
	_resume = _button("Ride on", close)
	top.add_child(_resume)
	top.add_child(_button("Choose another postcard", _leave))
	box.add_child(top)
	_slider(box, "Sound", 0.0, 1.0, _volume, func(v: float) -> void:
		_volume = v
		AudioServer.set_bus_volume_db(0, linear_to_db(maxf(v, 0.001))))
	_slider(box, "Camera lean", 0.0, 0.14, ride.player.camera_lean_amount, func(v: float) -> void: ride.player.camera_lean_amount = v)
	var options := HBoxContainer.new()
	var quality := OptionButton.new()
	for q in QUALITY:
		quality.add_item("Picture: " + q)
	quality.selected = quality_choice
	quality.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	quality.item_selected.connect(func(i: int) -> void:
		quality_choice = i
		_apply_quality())
	options.add_child(quality)
	var music := _button("Music: on" if ride.get_node("Sound").music_on else "Music: off", Callable())
	music.pressed.connect(func() -> void:
		ride.sound.set_music(not ride.sound.music_on)
		music.text = "Music: on" if ride.sound.music_on else "Music: off")
	options.add_child(music)
	options.add_child(_button("Bike colour", func() -> void: ride.player.apply_bike_style(ride.progression_service.select_next_cosmetic())))
	box.add_child(options)
	var grid := GridContainer.new()
	grid.columns = 4
	grid.add_theme_constant_override("h_separation", 12)
	for action: StringName in ACTIONS:
		grid.add_child(Hud.label(ACTIONS[action], 16, Catalog.FADED))
		var b := _button("", _rebind.bind(action))
		b.custom_minimum_size.x = 150
		grid.add_child(b)
		_keys[action] = b
	box.add_child(grid)
	_status = Hud.label("Select a key to change it.", 15, Catalog.FADED)
	box.add_child(_status)
	var shared := HBoxContainer.new()
	shared.add_child(_button("Host a shared ride", func() -> void: ride.multiplayer_service.host_session()))
	shared.add_child(_button("Join", func() -> void: ride.multiplayer_service.join_session()))
	shared.add_child(_button("Ride alone", func() -> void: ride.multiplayer_service.stop_session()))
	box.add_child(shared)
	_network = Hud.label("", 15, Catalog.FADED)
	box.add_child(_network)
	ride.multiplayer_service.status_changed.connect(func(s: String) -> void: _network.text = s)
	_network.text = ride.multiplayer_service.status
	_refresh_keys()


func _refresh_keys() -> void:
	for action: StringName in _keys:
		_keys[action].text = OS.get_keycode_string(ride.input_adapter.get_keyboard_binding(action))


func _rebind(action: StringName) -> void:
	_waiting = action
	_status.text = "Press a key for “%s”. Escape cancels." % ACTIONS[action]


func _input(event: InputEvent) -> void:
	if _waiting.is_empty() or not event is InputEventKey or not event.pressed or event.echo:
		return
	if event.physical_keycode != KEY_ESCAPE:
		ride.input_adapter.rebind_keyboard_action(_waiting, event.physical_keycode)
	_waiting = &""
	_status.text = "Select a key to change it."
	_refresh_keys()
	get_viewport().set_input_as_handled()


func _unhandled_input(event: InputEvent) -> void:
	if ride.is_ready and event.is_action_pressed("bike_menu"):
		if _overlay.visible:
			close()
		else:
			open()
		get_viewport().set_input_as_handled()


func open() -> void:
	_overlay.visible = true
	get_tree().paused = true
	_resume.grab_focus()


func close() -> void:
	_waiting = &""
	_overlay.visible = false
	get_tree().paused = false
	_save()


func _leave() -> void:
	close()
	ride.progression_service.save_profile()
	ride.multiplayer_service.stop_session()
	get_tree().change_scene_to_file(Catalog.MENU)


# ------------------------------------------------------------------ quality

func _apply_quality() -> void:
	ride.mood.set_quality(2 if quality_choice == 0 else quality_choice - 1)
	_slow = -4.0


## Graceful degradation: on Automatic, sustained slow frames step the picture
## down one tier. It never steps back up mid-ride, so the look cannot flicker.
func _process(delta: float) -> void:
	if quality_choice != 0 or not ride.is_ready or get_tree().paused or DisplayServer.get_name() == "headless":
		return
	if Engine.time_scale < 1.0 or delta > 0.5:
		return
	_slow = maxf(_slow + (delta if delta > 0.0205 else -delta * 1.5), -4.0)
	if _slow > 3.0 and ride.mood.quality > 0:
		ride.mood.set_quality(ride.mood.quality - 1)
		_slow = -4.0
