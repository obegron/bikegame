extends RefCounted
## Maps the material names used by worldgen kits onto painted shaders, tinted by a level theme.

const DIR := "res://assets/shaders/paint/"
const PAINT := "res://assets/paint/"
## name: [texture, repeats per metre, tint key or colour, roughness, tint mode, grime, normal depth]
const SURFACES := {
	"wall": ["plaster", 0.18, "wall", 0.92, 1, 1.0, 0.18],
	"clap": ["planks", 0.55, "wall", 0.8, 1, 0.5, 1.0],
	"timber": ["planks", 0.42, "timber", 0.85, 0, 0.5, 1.0],
	"planks_paint": ["planks", 0.42, "wall", 0.85, 1, 0.7, 1.0],
	"plasterw": ["plaster", 0.2, "plasterw", 0.92, 0, 0.9, 0.18],
	"trim": ["plaster", 0.5, "trim", 0.75, 0, 0.0, 0.1],
	"stone": ["stone", 0.42, "stone", 0.9, 0, 0.4, 1.0],
	"stone_light": ["plaster", 0.3, "stone_light", 0.9, 0, 0.8, 0.5],
	"capstone": ["plaster", 0.6, "stone_light", 0.85, 0, 0.0, 0.6],
	"rock": ["rock", 0.35, "rock", 0.95, 0, 0.0, 1.2],
	"roof": ["tiles", 0.36, "roof", 0.85, 0, 0.0, 1.1],
	"kawara": ["tiles", 0.42, "kawara", 0.55, 0, 0.0, 1.0],
	"shingle": ["shingle", 0.42, "shingle", 0.9, 0, 0.0, 1.0],
	"tin": ["planks", 0.62, "tin", 0.5, 0, 0.0, 1.3],
	"tinblue": ["planks", 0.62, "tinblue", 0.5, 0, 0.0, 1.3],
	"tingrey": ["planks", 0.62, "tingrey", 0.45, 0, 0.0, 1.3],
	"thatch": ["planks", 0.9, "thatch", 1.0, 0, 0.0, 1.2],
	"wood": ["planks", 0.7, "wood", 0.8, 0, 0.0, 0.8],
	"planks": ["planks", 0.45, "deck", 0.85, 0, 0.0, 1.0],
	"shutter": ["planks", 0.8, "accent", 0.7, 2, 0.0, 0.5],
	"tilefloor": ["slabs", 0.4, "stone_light", 0.9, 0, 0.0, 0.7],
	"cobbles": ["cobble", 0.33, "stone", 0.85, 0, 0.0, 1.0],
	"metalf": ["plaster", 0.5, Color("4b5156"), 0.45, 0, 0.0, 0.2],
	"lacquer": ["plaster", 0.6, Color("b8392b"), 0.45, 0, 0.0, 0.3],
	"mosaic": ["brick", 1.4, "mosaic", 0.35, 0, 0.0, 0.8],
	"snow": ["plaster", 0.2, Color("eef4ff"), 0.7, 0, 0.0, 0.6],
	"waterd": ["plaster", 0.3, Color("4f9aa0"), 0.08, 0, 0.0, 0.3],
	"bark": ["planks", 1.1, Color("6e5644"), 0.95, 0, 0.0, 1.0],
	"birch": ["plaster", 1.2, Color("77736a"), 0.9, 0, 0.0, 0.6],
}
const FALLBACK := {
	"wood": "#6d4a32", "trim": "#f4eee0", "stone": "#b5aa9a", "roof": "#b06040", "timber": "#8a5a38",
	"plasterw": "#efe6d6", "kawara": "#56606c", "shingle": "#5c5450", "thatch": "#a98d5e", "mosaic": "#2f8f96", "tin": "#a9563c", "tinblue": "#4f93a0", "tingrey": "#b9bfb8",
}

var theme: Dictionary
var noise: Texture2D = load(PAINT + "noise.png")
var _cache := {}


func _init(level_theme: Dictionary) -> void:
	theme = level_theme


func color(key: String) -> Color:
	var mats: Dictionary = theme.get("mats", {})
	match key:
		"wall": return Color("e8dcc8")
		"rock": return Color(String(theme.rock_tint))
		"stone_light": return color("stone").lightened(0.28)
		"deck": return Color(String(mats.get("wood", FALLBACK.wood))).lightened(0.22)
	return Color(String(mats.get(key, FALLBACK.get(key, "#b0a090"))))


func shader(file: String) -> ShaderMaterial:
	var material := ShaderMaterial.new()
	material.shader = load(DIR + file + ".gdshader")
	material.set_shader_parameter("noise_tex", noise)
	return material


## kind is the plant species for foliage, so each species can have its own palette.
func get_material(name: String, kind := "") -> ShaderMaterial:
	var id := name + "|" + kind
	if _cache.has(id):
		return _cache[id]
	var m: ShaderMaterial
	if SURFACES.has(name):
		m = _surface(SURFACES[name])
	else:
		match name:
			"glass":
				m = shader("glass")
				m.set_shader_parameter("lit_share", float(theme.get("lit_share", 0.62)))
			"leafcard", "leafsmall", "bloomcard", "bough", "boughsnow", "frond", "leaf", "bloom":
				m = _foliage(name, kind)
			"glow":
				m = _plain(0.5, 0.0, 0.0, 0.25, 3.2)
			"neon":
				m = _plain(0.4, 0.0, 0.0, 0.35, 2.6)
			"neonink":
				m = _plain(0.4, 0.0, 0.0, 0.9, 1.5)
			"cloth":
				m = _plain(0.95, 0.0, 1.0, 0.0, 0.0)
			"metal":
				m = _plain(0.42, 0.55, 0.0, 0.0, 0.0)
			_:
				m = _plain(0.6, 0.0, 0.0, 0.0, 0.0)
	m.resource_name = name
	_cache[id] = m
	return m


func _surface(s: Array) -> ShaderMaterial:
	var m := shader("surface")
	m.set_shader_parameter("tone_tex", load(PAINT + s[0] + "_a.png"))
	m.set_shader_parameter("normal_tex", load(PAINT + s[0] + "_n.png"))
	m.set_shader_parameter("scale", Vector2(s[1], s[1]))
	m.set_shader_parameter("roughness", s[3])
	m.set_shader_parameter("mode", s[4])
	m.set_shader_parameter("grime", s[5])
	m.set_shader_parameter("normal_depth", s[6])
	if s[2] is Color:
		m.set_shader_parameter("tint", s[2])
	elif s[2] == "accent":
		var accents: Array = theme.mats.accents
		for i in 3:
			m.set_shader_parameter("accent_" + "abc"[i], Color(String(accents[i])))
	else:
		m.set_shader_parameter("tint", color(s[2]))
		if theme.has("street_glow") and s[2] in ["wall", "trim", "stone"]:
			m.set_shader_parameter("street_glow", Vector3(1.0, 0.72, 0.42) * float(theme.street_glow) * (0.5 if s[2] == "stone" else 1.0))
		if s[2] == "wall" and theme.has("brick_walls"):
			m.set_shader_parameter("tone_tex", load(PAINT + "brick_a.png"))
			m.set_shader_parameter("normal_tex", load(PAINT + "brick_n.png"))
			m.set_shader_parameter("scale", Vector2(0.62, 0.62))
			m.set_shader_parameter("normal_depth", 0.9)
	return m


func _plain(rough: float, metal: float, cloth: float, day: float, night: float) -> ShaderMaterial:
	var m := shader("plain")
	m.set_shader_parameter("roughness", rough)
	m.set_shader_parameter("metallic", metal)
	m.set_shader_parameter("cloth", cloth)
	m.set_shader_parameter("glow_day", day)
	m.set_shader_parameter("glow_night", night)
	return m


func _foliage(name: String, kind: String) -> ShaderMaterial:
	var m := shader("foliage")
	var file: String = {
		"leafcard": "leaf_round", "leafsmall": "leaf_small", "bloomcard": "leaf_blossom", "bough": "leaf_bough",
		"boughsnow": "leaf_bough", "frond": "leaf_frond", "leaf": "leaf_small", "bloom": "leaf_blossom",
	}[name]
	m.set_shader_parameter("leaf_tex", load(PAINT + file + ".png"))
	var leaves: Dictionary = theme.leaves
	var pair: Array = leaves.get(kind, leaves.get("bush", ["#8cb04c", "#33593a"]))
	if name in ["leaf", "bloom"]:
		m.set_shader_parameter("tinted", true)
		m.set_shader_parameter("vary", 0.0)
	elif name == "bloomcard" and kind != "blossom":
		var bloom := Color(String(theme.blooms[0]))
		pair = [bloom.lightened(0.15).to_html(false), bloom.darkened(0.45).to_html(false)]
	elif name == "boughsnow":
		pair = ["#ffffff", "#9fb4d4"]
	m.set_shader_parameter("lit", Color(String(pair[0])))
	m.set_shader_parameter("shade", Color(String(pair[1])))
	return m
