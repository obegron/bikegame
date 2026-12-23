extends Control
## The postcard rack: eight places to deliver.

const Catalog := preload("res://src/postcard/catalog.gd")
const Hud := preload("res://src/postcard/hud.gd")
const TILT := [-2.0, 1.3, -0.9, 1.7, 1.2, -1.4, 1.9, -1.1]

var cards: Array[Button] = []


func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	theme = Catalog.ui_theme()
	get_viewport().msaa_2d = Viewport.MSAA_4X
	var wall := ColorRect.new()
	wall.color = Color("28424a")
	wall.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(wall)
	var title := Hud.label("Where to today?", 54, Catalog.PAPER, true)
	title.position = Vector2(64, 18)
	add_child(title)
	var profile := Hud.label(_profile_line(), 17, Color("b9cdc9"))
	profile.position = Vector2(68, 82)
	add_child(profile)
	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	center.offset_top = 112
	center.offset_bottom = -56
	add_child(center)
	var grid := GridContainer.new()
	grid.columns = 4
	grid.add_theme_constant_override("h_separation", 24)
	grid.add_theme_constant_override("v_separation", 30)
	center.add_child(grid)
	for i in Catalog.LEVELS.size():
		grid.add_child(_card(i))
	var foot := HBoxContainer.new()
	foot.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	foot.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	foot.grow_vertical = Control.GROW_DIRECTION_BEGIN
	foot.offset_right = -40
	foot.offset_bottom = -14
	foot.add_theme_constant_override("separation", 12)
	for item in [["The original islands", func() -> void: get_tree().change_scene_to_file("res://scenes/level_select.tscn")], ["Quit", func() -> void: get_tree().quit()]]:
		var b := Button.new()
		b.text = item[0]
		b.pressed.connect(item[1])
		foot.add_child(b)
	add_child(foot)
	# The grid clears rotation whenever it lays its children out.
	grid.sort_children.connect(func() -> void:
		for i in cards.size():
			cards[i].rotation_degrees = 0.0 if cards[i].has_focus() else TILT[i], CONNECT_DEFERRED)
	cards[maxi(0, Catalog.LEVELS.find(Catalog.next_level))].grab_focus.call_deferred()


func _profile_line() -> String:
	var progress := ProgressionService.new()
	var saved: Dictionary = progress._load_profile()
	progress.free()
	var economy: Dictionary = saved.get("economy", {})
	if int(economy.get("deliveries", 0)) == 0:
		return "Pick a postcard, then follow the arrows to your first delivery."
	return "%d deliveries   ·   %.2f earned" % [int(economy.deliveries), float(economy.get("money", 0.0))]


func _card(i: int) -> Button:
	var id: String = Catalog.LEVELS[i]
	var meta := PostcardWorld.read_meta(id)
	var card := Button.new()
	card.name = id
	card.custom_minimum_size = Vector2(284, 232)
	for state in ["normal", "hover", "pressed", "disabled"]:
		card.add_theme_stylebox_override(state, Catalog.paper(4))
	var focus := Catalog.paper(4)
	focus.border_color = Catalog.GOLD
	focus.set_border_width_all(4)
	focus.set_expand_margin_all(4)
	focus.draw_center = false
	card.add_theme_stylebox_override("focus", focus)
	var picture := TextureRect.new()
	picture.texture = Catalog.picture(id)
	picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	picture.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	picture.position = Vector2(10, 10)
	picture.size = Vector2(264, 148)
	picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
	card.add_child(picture)
	var town := Hud.label(String(meta.title), 27, Catalog.INK, true)
	town.position = Vector2(12, 157)
	card.add_child(town)
	var number := Hud.label(str(i + 1), 22, Catalog.CORAL, true)
	number.position = Vector2(258, 161)
	card.add_child(number)
	var line := Hud.label(String(meta.tagline), 11, Catalog.FADED)
	line.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	line.add_theme_constant_override("line_spacing", -2)
	line.position = Vector2(12, 191)
	line.size = Vector2(262, 34)
	card.add_child(line)
	card.pivot_offset = card.custom_minimum_size * 0.5
	card.pressed.connect(start.bind(id))
	card.mouse_entered.connect(card.grab_focus)
	card.focus_entered.connect(_lift.bind(card, 0.0, 1.05))
	card.focus_exited.connect(_lift.bind(card, TILT[i], 1.0))
	cards.append(card)
	return card


func _lift(card: Button, angle: float, size_to: float) -> void:
	card.z_index = 1 if size_to > 1.0 else 0
	var tween := create_tween().set_parallel().set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tween.tween_property(card, "rotation_degrees", angle, 0.22)
	tween.tween_property(card, "scale", Vector2.ONE * size_to, 0.22)


func start(id: String) -> void:
	Catalog.next_level = id
	for card in cards:
		card.disabled = true
	get_tree().change_scene_to_file(Catalog.SCENE)


func _unhandled_key_input(event: InputEvent) -> void:
	if event.pressed and not event.echo:
		var i: int = event.physical_keycode - KEY_1
		if i >= 0 and i < Catalog.LEVELS.size():
			start(Catalog.LEVELS[i])
