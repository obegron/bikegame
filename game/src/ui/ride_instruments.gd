extends Control

const GOLD := Color("ffcd60")
const MINT := Color("72f0cd")
const INK := Color("102b38", 0.96)

@onready var hud = get_parent()
var _panel := StyleBoxFlat.new()


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_preset(PRESET_BOTTOM_LEFT)
	offset_left = 18
	offset_top = -140
	offset_right = 270
	offset_bottom = -18
	_panel.bg_color = INK
	_panel.set_corner_radius_all(24)
	_panel.shadow_size = 6
	_panel.shadow_color = Color(0, 0, 0, 0.22)


func _process(_delta: float) -> void:
	queue_redraw()


func _draw() -> void:
	var rider = hud.player
	var order = hud.game.get_active_order()
	var offers: Array = hud.game.get_offers()
	var navigating := order != null or not offers.is_empty()
	draw_style_box(_panel, Rect2(0, 0, 242 if navigating else 122, 122))
	var speed: float = rider.get_speed_kph()
	var centre := Vector2(61, 61)
	var start := PI * 0.75
	var sweep := PI * 1.5
	draw_arc(centre, 46, start, start + sweep, 64, Color("345464"), 7, true)
	if speed > 0.1:
		draw_arc(centre, 46, start, start + sweep * minf(speed / 56, 1), 64, MINT, 7, true)
	_text(centre + Vector2(0, 11), str(roundi(speed)), 36, Color.WHITE)
	_text(centre + Vector2(0, 38), "km/h", 14, MINT)
	if not navigating:
		return

	var target: Vector3 = order.get_objective_position() if order != null else offers[0].pickup_position
	var dropoff: bool = order != null and order.state == DeliveryOrder.State.TO_DROPOFF
	var color := MINT if dropoff else GOLD
	var local: Vector3 = rider.to_local(target)
	var direction := Vector2(local.x, local.z).normalized()
	var side := direction.orthogonal()
	var pivot := Vector2(178, 52)
	var stage := "DROP-OFF" if dropoff else "PICKUP"
	_text(Vector2(178, 23), stage if order != null else "OFFER", 13, color)
	draw_line(Vector2(120, 19), Vector2(120, 103), Color("345464"), 2)
	if not direction.is_zero_approx():
		draw_colored_polygon(PackedVector2Array([
			pivot + direction * 21, pivot - direction * 15 + side * 15,
			pivot - direction * 8, pivot - direction * 15 - side * 15,
		]), color)
	_text(Vector2(178, 104), "%d m" % roundi(local.length()), 21, Color.WHITE)


func _text(at: Vector2, value: String, pixels: int, color: Color) -> void:
	draw_string(get_theme_default_font(), at - Vector2(56, 0), value,
		HORIZONTAL_ALIGNMENT_CENTER, 112, pixels, color)
