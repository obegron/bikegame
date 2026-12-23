extends RefCounted
## The postcard rack, in the order a new courier meets them.

const LEVELS := ["porto", "tulpen", "alpen", "kasumi", "nordlys", "tamrit", "mayari", "vernara"]
const SCENE := "res://scenes/postcard_ride.tscn"
const MENU := "res://scenes/postcard_menu.tscn"

const PAPER := Color("fbf3e0")
const INK := Color("3a2a26")
const FADED := Color("8a7364")
const CORAL := Color("e0563f")
const GOLD := Color("f2a93b")
const MINT := Color("2f9e86")

static var next_level := "porto"
static var _title: Font
static var _body := {}


static func title_font() -> Font:
	if _title == null:
		_title = load("res://assets/fonts/CaveatBrush-Regular.ttf")
	return _title


static func body_font(weight := 700) -> Font:
	if not _body.has(weight):
		var font := FontVariation.new()
		font.base_font = load("res://assets/fonts/Nunito.ttf")
		font.variation_opentype = {TextServerManager.get_primary_interface().name_to_tag("wght"): weight}
		_body[weight] = font
	return _body[weight]


static func paper(radius := 14, color := PAPER, shadow := 14) -> StyleBoxFlat:
	var box := StyleBoxFlat.new()
	box.bg_color = color
	box.set_corner_radius_all(radius)
	box.shadow_color = Color(0.12, 0.06, 0.04, 0.28)
	box.shadow_size = shadow
	box.shadow_offset = Vector2(0, 5)
	box.set_content_margin_all(18)
	return box


static func ui_theme() -> Theme:
	var theme := Theme.new()
	theme.default_font = body_font(700)
	theme.default_font_size = 17
	theme.set_color("font_color", "Label", INK)
	var states := {
		"normal": paper(10, Color("f1e2c4"), 0), "hover": paper(10, Color("ffe2a4"), 0), "pressed": paper(10, GOLD, 0),
		"focus": paper(10, Color("ffe2a4"), 0), "disabled": paper(10, Color("e8dcc6"), 0),
	}
	states.focus.border_color = CORAL
	states.focus.set_border_width_all(3)
	for type in ["Button", "OptionButton"]:
		for key: String in states:
			var box: StyleBoxFlat = states[key]
			box.content_margin_left = 16
			box.content_margin_right = 16
			box.content_margin_top = 8
			box.content_margin_bottom = 8
			theme.set_stylebox(key, type, box)
		for c in ["font_color", "font_hover_color", "font_focus_color", "font_pressed_color", "font_hover_pressed_color"]:
			theme.set_color(c, type, INK)
	return theme


static func picture(id: String) -> Texture2D:
	var path := "res://assets/postcards/%s.jpg" % id
	return load(path) if ResourceLoader.exists(path) else load("res://levels/%s/map.png" % id)
