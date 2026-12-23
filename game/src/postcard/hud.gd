extends CanvasLayer
## Paper HUD. It stays quiet on the open road and opens up when there is a decision to make.

const Catalog := preload("res://src/postcard/catalog.gd")
const Minimap := preload("res://src/postcard/minimap.gd")
const Stars := preload("res://src/postcard/stars.gd")
const CustomerCatalog := preload("res://src/core/customer_catalog.gd")
const AchievementCatalog := preload("res://src/core/achievement_catalog.gd")

@onready var ride = get_parent()

var _root := Control.new()
var _play := Control.new()
var _loading: Control
var _bar: ProgressBar
var _flash := ColorRect.new()
var _card: PanelContainer
var _kind: Label
var _title: Label
var _detail: Label
var _budget: ProgressBar
var _budget_fill: StyleBoxFlat
var _hint: Label
var _speed: Label
var _wallet: Label
var _clock: Label
var _result: PanelContainer
var _portrait: TextureRect
var _who: Label
var _line: Label
var _stars: Control
var _paid: Label
var _toast: Label
var _map: Control
var _flash_tween: Tween
var _toast_tween: Tween
var _card_shift := 0.0


func _ready() -> void:
	layer = 5
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.theme = Catalog.ui_theme()
	add_child(_root)
	_play.set_anchors_preset(Control.PRESET_FULL_RECT)
	_play.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_play.visible = false
	_root.add_child(_play)
	_flash.set_anchors_preset(Control.PRESET_FULL_RECT)
	_flash.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_flash.color = Color.TRANSPARENT
	_root.add_child(_flash)
	_build_card()
	_build_corners()
	_build_result()
	ride.delivery_result_available.connect(_show_result)


static func label(text: String, size: int, color := Catalog.INK, title := false, weight := 700) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_override("font", Catalog.title_font() if title else Catalog.body_font(weight))
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


## Text that sits straight on the picture needs its own contrast.
static func outlined(text: String, size: int, title := false) -> Label:
	var l := label(text, size, Catalog.PAPER, title, 800)
	l.add_theme_color_override("font_outline_color", Color(0.16, 0.09, 0.08, 0.85))
	l.add_theme_constant_override("outline_size", 7)
	return l


static func progress_bar(color: Color, height := 9.0) -> ProgressBar:
	var bar := ProgressBar.new()
	bar.show_percentage = false
	bar.max_value = 1.0
	bar.step = 0.0
	bar.custom_minimum_size.y = height
	for pair in [["background", Color("e4d3b2")], ["fill", color]]:
		var box := StyleBoxFlat.new()
		box.bg_color = pair[1]
		box.set_corner_radius_all(5)
		bar.add_theme_stylebox_override(pair[0], box)
	return bar


func _build_card() -> void:
	_card = PanelContainer.new()
	_card.add_theme_stylebox_override("panel", Catalog.paper())
	_card.set_anchors_preset(Control.PRESET_CENTER_TOP)
	_card.custom_minimum_size.x = 430
	_card.position = Vector2(-215, 20)
	_card.visible = false
	_play.add_child(_card)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 3)
	_card.add_child(box)
	_kind = label("", 14, Catalog.CORAL, false, 900)
	_title = label("", 32, Catalog.INK, true)
	_title.clip_text = true
	_title.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	_detail = label("", 17, Catalog.FADED)
	_budget = progress_bar(Catalog.MINT)
	_budget_fill = _budget.get_theme_stylebox("fill")
	_hint = label("", 15, Catalog.INK, false, 800)
	for node in [_kind, _title, _detail, _budget, _hint]:
		box.add_child(node)


func _build_corners() -> void:
	_map = Minimap.new()
	_map.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	_map.offset_left = -212
	_map.offset_top = -212
	_map.offset_right = -18
	_map.offset_bottom = -18
	_map.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_play.add_child(_map)
	_speed = outlined("0", 58, true)
	_speed.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	_speed.offset_left = 28
	_speed.offset_top = -92
	_play.add_child(_speed)
	_wallet = outlined("", 21)
	_wallet.position = Vector2(26, 20)
	_play.add_child(_wallet)
	_clock = outlined("", 21)
	_clock.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	_clock.offset_left = -326
	_clock.offset_right = -26
	_clock.offset_top = 20
	_clock.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_play.add_child(_clock)
	_toast = outlined("", 30, true)
	_toast.set_anchors_preset(Control.PRESET_FULL_RECT)
	_toast.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_toast.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_toast.offset_top = -190
	_toast.modulate.a = 0.0
	_play.add_child(_toast)


func _build_result() -> void:
	_result = PanelContainer.new()
	_result.add_theme_stylebox_override("panel", Catalog.paper())
	_result.set_anchors_preset(Control.PRESET_CENTER_TOP)
	_result.custom_minimum_size = Vector2(560, 0)
	_result.position = Vector2(-280, 20)
	_result.visible = false
	_play.add_child(_result)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 18)
	_result.add_child(row)
	_portrait = TextureRect.new()
	_portrait.custom_minimum_size = Vector2(112, 112)
	_portrait.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_portrait.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	row.add_child(_portrait)
	var box := VBoxContainer.new()
	box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	box.add_theme_constant_override("separation", 2)
	row.add_child(box)
	_who = label("", 27, Catalog.INK, true)
	_line = label("", 17, Catalog.FADED)
	_line.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_line.custom_minimum_size.x = 380
	_stars = Stars.new()
	_paid = label("", 18, Catalog.MINT, false, 900)
	for node in [_who, _line, _stars, _paid]:
		box.add_child(node)


# ------------------------------------------------------------------ loading

## The postcard is on screen before the first metre of the world exists.
func show_loading(id: String) -> void:
	var meta := PostcardWorld.read_meta(id)
	_loading = Control.new()
	_loading.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.add_child(_loading)
	var back := ColorRect.new()
	back.color = Catalog.INK
	back.set_anchors_preset(Control.PRESET_FULL_RECT)
	_loading.add_child(back)
	var picture := TextureRect.new()
	picture.texture = Catalog.picture(id)
	picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	picture.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	picture.set_anchors_preset(Control.PRESET_FULL_RECT)
	_loading.add_child(picture)
	var strip := PanelContainer.new()
	strip.add_theme_stylebox_override("panel", Catalog.paper())
	strip.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	strip.offset_left = 44
	strip.offset_top = -204
	strip.offset_bottom = -44
	strip.custom_minimum_size.x = 540
	_loading.add_child(strip)
	var box := VBoxContainer.new()
	strip.add_child(box)
	box.add_child(label("Greetings from " + String(meta.title), 40, Catalog.INK, true))
	box.add_child(label(String(meta.tagline), 17, Catalog.FADED))
	_bar = progress_bar(Catalog.CORAL)
	box.add_child(_bar)


func set_loading(step: float) -> void:
	if _bar:
		_bar.value = step


func begin() -> void:
	_map.setup(ride)
	_play.visible = true
	if _loading:
		var tween := create_tween()
		tween.tween_property(_loading, "modulate:a", 0.0, 0.6)
		tween.tween_callback(_loading.queue_free)
		_loading = null


# ----------------------------------------------------------------- feedback

func impact(color: Color) -> void:
	if _flash_tween:
		_flash_tween.kill()
	_flash.color = Color(color, 0.30)
	_flash_tween = create_tween().set_ignore_time_scale(true)
	_flash_tween.tween_property(_flash, "color:a", 0.0, 0.28)


func toast(text: String) -> void:
	if _toast_tween:
		_toast_tween.kill()
	_toast.text = text
	_toast.modulate.a = 1.0
	_toast_tween = create_tween()
	_toast_tween.tween_interval(1.6)
	_toast_tween.tween_property(_toast, "modulate:a", 0.0, 0.5)


func _show_result(result: Dictionary) -> void:
	var customer := result.has("customer_id")
	_stars.visible = customer
	_line.visible = customer
	if customer:
		_portrait.texture = CustomerCatalog.get_portrait(String(result.customer_id))
		_who.text = String(result.customer_name)
		_line.text = String(result.customer_dialogue)
		_stars.value = float(result.rating)
		_paid.text = "+%.2f" % float(result.pay)
		if float(result.tip) > 0.0:
			_paid.text += "   including a %.2f tip" % float(result.tip)
		if float(result.get("streak_bonus", 0.0)) > 0.0:
			_paid.text += "   five-star streak!"
	elif result.has("achievement"):
		_portrait.texture = AchievementCatalog.get_badge(String(result.get("achievement_id", "")))
		_who.text = String(result.achievement)
		_paid.text = "New badge"
	_result.visible = true
	_result.reset_size()
	_result.pivot_offset = _result.size * 0.5
	_result.scale = Vector2(0.86, 0.86)
	create_tween().tween_property(_result, "scale", Vector2.ONE, 0.32).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


# -------------------------------------------------------------- every frame

func _process(_delta: float) -> void:
	if not ride.is_ready:
		return
	_speed.text = "%d km/h" % roundi(ride.player.get_speed_kph())
	var money: Dictionary = ride.get_economy_snapshot()
	_wallet.text = "%.2f earned    %d delivered" % [float(money.money), int(money.deliveries)]
	_clock.text = "%s    %.1f km" % [ride.world_clock.get_time_text(), ride.distance_ridden_m / 1000.0]
	var showing: bool = ride.result_display_seconds > 0.0
	_result.visible = showing
	_update_card(showing)


func _key(action: StringName, pad: String) -> String:
	if ride.input_adapter.get_device_id() >= 0:
		return pad
	return OS.get_keycode_string(ride.input_adapter.get_keyboard_binding(action))


func _update_card(hidden: bool) -> void:
	var order = ride.get_active_order()
	var offers: Array = ride.get_offers()
	_card.visible = not hidden and (order != null or not offers.is_empty())
	if not _card.visible:
		return
	if order == null:
		var offer = offers[0]
		var left: float = ride.get_offer_remaining_seconds(offer)
		_kind.text = "NEW DELIVERY   ·   %s" % String(offer.kind).to_upper()
		_title.text = offer.pickup_name
		_detail.text = "to %s   ·   pays %.2f" % [offer.dropoff_name, offer.base_pay]
		_set_budget(left / ride.order_service.offer_timeout_seconds, Catalog.GOLD)
		_hint.text = "%s  accept        %s  pass" % [_key(&"bike_accept", "A"), _key(&"bike_decline", "X")]
		_hint.visible = true
		return
	var dropping: bool = order.state == ride.DeliveryOrderType.State.TO_DROPOFF
	var spare: float = order.estimate_seconds - order.elapsed_seconds
	_kind.text = "DELIVER TO %s" % String(order.customer_name).to_upper() if dropping else "COLLECT FROM"
	_title.text = order.get_objective_name()
	_detail.text = "%d m by road   ·   %s" % [roundi(ride.get_objective_distance()), "%d s to spare" % ceili(spare) if spare > 0.0 else "running late"]
	_set_budget(spare / order.estimate_seconds, Catalog.MINT if spare > 15.0 else Catalog.CORAL)
	_hint.visible = false


func _set_budget(value: float, color: Color) -> void:
	_budget.value = clampf(value, 0.0, 1.0)
	_budget_fill.bg_color = color
	_card.reset_size()
