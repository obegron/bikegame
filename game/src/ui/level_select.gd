extends Control
class_name LevelSelect

const LEVEL_SCENES := {
	"caledonian": "res://scenes/delivery_game.tscn",
	"monaco": "res://scenes/monaco_game.tscn",
}

@onready var _caledonian_button: Button = %CaledonianButton
@onready var _monaco_button: Button = %MonacoButton


func _ready() -> void:
	_connect_level_buttons()
	for button: Button in [_caledonian_button, _monaco_button]:
		var preview := button.get_node("../View") as TextureRect
		button.mouse_entered.connect(button.grab_focus)
		preview.mouse_entered.connect(button.grab_focus)
		preview.gui_input.connect(_preview_input.bind(button))
		button.focus_entered.connect(_highlight.bind(preview, true))
		button.focus_exited.connect(_highlight.bind(preview, false))
		preview.modulate = Color("aac2cc")
	_focus_default_level()
	queue_redraw()


func _connect_level_buttons() -> void:
	_caledonian_button.pressed.connect(start_level.bind("caledonian"))
	_monaco_button.pressed.connect(start_level.bind("monaco"))


func _focus_default_level() -> void:
	_caledonian_button.grab_focus()


func start_level(level_id: String) -> void:
	var scene_path := get_level_scene_path(level_id)
	if scene_path.is_empty():
		return
	_caledonian_button.disabled = true
	_monaco_button.disabled = true
	get_tree().change_scene_to_file(scene_path)


func get_level_scene_path(level_id: String) -> String:
	return String(LEVEL_SCENES.get(level_id, ""))


func _unhandled_input(event: InputEvent) -> void:
	if not event is InputEventKey or not event.pressed or event.echo:
		return
	if event.physical_keycode == KEY_ESCAPE:
		get_tree().change_scene_to_file("res://scenes/postcard_menu.tscn")
	elif event.physical_keycode == KEY_1:
		start_level("caledonian")
	elif event.physical_keycode == KEY_2:
		start_level("monaco")


func _preview_input(event: InputEvent, button: Button) -> void:
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		if not button.disabled:
			button.pressed.emit()


func _highlight(preview: TextureRect, selected: bool) -> void:
	var tint := Color.WHITE if selected else Color("aac2cc")
	create_tween().tween_property(preview, "modulate", tint, 0.16)


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color("102b38"))
	# Contours around two off-screen hilltops frame the island photographs.
	for origin in [Vector2.ZERO, size]:
		for band in range(1, 25):
			var contour := PackedVector2Array()
			for i in 121:
				var angle := TAU * i / 120.0
				var radius := band * 26.0 + 29.0 * sin(angle * 4 + band * 0.16)
				contour.append(origin + Vector2.from_angle(angle) * radius)
			draw_polyline(contour, Color("72f0cd", 0.07), 1.4, true)
