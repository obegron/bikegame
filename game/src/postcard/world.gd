extends Node3D
class_name PostcardWorld
## Builds a playable postcard from the data baked by worldgen/bake.py.

signal progress(step: float)

const HALF := 256
const SIZE := 513
const Materials := preload("res://src/postcard/materials.gd")
const KIT_DIR := "res://assets/kits/"
const PAINT := "res://assets/paint/"
const FLORA_SWAP := 92.0

@export var level_id := "porto"

var data := {}
var theme := {}
var materials: Materials
var heights := PackedFloat32Array()
var water_level := 0.0
var lamp_positions := PackedVector3Array()
var ground_material: ShaderMaterial
var blade_layers: Array[MultiMeshInstance3D] = []
var spinners: Array[Node3D] = []

var _textures := {}
var _kits := {}
var _nav := AStar3D.new()


static func level_dir(id: String) -> String:
	return "res://levels/%s/" % id


static func read_meta(id: String) -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string(level_dir(id) + "level.json"))


## Yields between stages so the loading postcard can animate.
func build(id: String) -> void:
	level_id = id
	data = read_meta(id)
	theme = data.theme
	water_level = data.water
	materials = Materials.new(theme)
	_load_fields()
	await _step(0.15)
	_build_terrain()
	_build_far()
	_build_water()
	await _step(0.3)
	_build_extras()
	_build_colliders()
	_build_navigation()
	await _step(0.4)
	await _build_instances()
	_build_grass()
	_build_signs()
	for p in data.lamps:
		lamp_positions.append(Vector3(p[0], p[1], p[2]))
	await _step(1.0)


func _step(amount: float) -> void:
	progress.emit(amount)
	if is_inside_tree():
		await get_tree().process_frame


func _raw(file: String) -> PackedByteArray:
	return FileAccess.get_file_as_bytes(level_dir(level_id) + file).decompress_dynamic(-1, FileAccess.COMPRESSION_GZIP)


func _texture(file: String, size: int, format: Image.Format) -> ImageTexture:
	return ImageTexture.create_from_image(Image.create_from_data(size, size, false, format, _raw(file)))


func _load_fields() -> void:
	heights = _raw("height.bin").to_float32_array()
	_textures = {
		"height_tex": _texture("height.bin", SIZE, Image.FORMAT_RF),
		"sdf_tex": _texture("sdf.bin", 2048, Image.FORMAT_RH),
		"splat_tex": _texture("splat.bin", 1024, Image.FORMAT_RGBA8),
		"zone_tex": _texture("zone.bin", 1024, Image.FORMAT_RGBA8),
	}


# ------------------------------------------------------------------ queries

func ground_height_at(x: float, z: float) -> float:
	var gx := clampf(x + HALF, 0.0, SIZE - 1.001)
	var gz := clampf(z + HALF, 0.0, SIZE - 1.001)
	var ix := int(gx)
	var iz := int(gz)
	var fx := gx - ix
	var fz := gz - iz
	var i := iz * SIZE + ix
	return lerpf(lerpf(heights[i], heights[i + 1], fx), lerpf(heights[i + SIZE], heights[i + SIZE + 1], fx), fz)


func start_transform() -> Transform3D:
	var p: Array = data.start.position
	return Transform3D(Basis(Vector3.UP, float(data.start.yaw)), Vector3(p[0], p[1], p[2]))


func pickup_locations() -> Array[Dictionary]:
	return _stops(data.pickups)


func dropoff_locations() -> Array[Dictionary]:
	return _stops(data.dropoffs)


func _stops(source: Array) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for s: Dictionary in source:
		out.append({"name": String(s.name), "position": Vector3(s.position[0], s.position[1], s.position[2]), "bridge": true})
		if s.has("dish"):
			out[-1].dish = String(s.dish)
	return out


## Street route between two points, used by the map trail and delivery estimates.
func route(from: Vector3, to: Vector3) -> PackedVector3Array:
	return _nav.get_point_path(_nav.get_closest_point(from), _nav.get_closest_point(to))


func route_length(from: Vector3, to: Vector3) -> float:
	var path := route(from, to)
	var total := 0.0
	for i in range(1, path.size()):
		total += path[i].distance_to(path[i - 1])
	return total


func nearest_road_transform(p: Vector3, facing: Vector3) -> Transform3D:
	var id := _nav.get_closest_point(p)
	var at := _nav.get_point_position(id)
	var best := Vector3.FORWARD
	for other in _nav.get_point_connections(id):
		var d := (_nav.get_point_position(other) - at) * Vector3(1, 0, 1)
		if best == Vector3.FORWARD or d.normalized().dot(facing) > best.dot(facing):
			best = d.normalized()
	return Transform3D(Basis.looking_at(best, Vector3.UP), at)


# ------------------------------------------------------------------ terrain

func _ground_shader(file: String) -> ShaderMaterial:
	var m := materials.shader(file)
	for key: String in _textures:
		m.set_shader_parameter(key, _textures[key])
	for i in 3:
		m.set_shader_parameter("grass_" + "abc"[i], Color(String(theme.grass[i])))
	if theme.has("field"):
		m.set_shader_parameter("field_band", float(theme.get("field_band", 7.0)))
		m.set_shader_parameter("paddy", 1.0 if theme.get("crop", "") == "rice" else 0.0)
		for i in 4:
			m.set_shader_parameter("field_" + "abcd"[i], Color(String(theme.field[i])))
	return m


func _terrain_material(far: bool) -> ShaderMaterial:
	var m := _ground_shader("terrain")
	for pair in [["road", String(theme.road)], ["walk", String(theme.walk)], ["path", "gravel"], ["rock", "rock"]]:
		m.set_shader_parameter(pair[0] + "_a", load(PAINT + pair[1] + "_a.png"))
		m.set_shader_parameter(pair[0] + "_n", load(PAINT + pair[1] + "_n.png"))
	for key in ["road_tint", "walk_tint", "path_tint", "rock_tint", "sand_tint", "kerb_tint"]:
		if theme.has(key):
			m.set_shader_parameter(key, Color(String(theme[key])))
	m.set_shader_parameter("grassy", float(theme.get("grassy", 1.0)))
	m.set_shader_parameter("road_scale", {"brick": 0.5, "asphalt": 0.2, "slabs": 0.32, "gravel": 0.4}.get(theme.road, 0.33))
	m.set_shader_parameter("water_level", water_level)
	m.set_shader_parameter("far", far)
	return m


func _build_terrain() -> void:
	ground_material = _terrain_material(false)
	var mesh := _grid_mesh(128)
	var span := 128.0
	for cz in 4:
		for cx in 4:
			var chunk := MeshInstance3D.new()
			chunk.mesh = mesh
			chunk.material_override = ground_material
			chunk.position = Vector3(-HALF + cx * span, 0, -HALF + cz * span)
			chunk.custom_aabb = AABB(Vector3(0, -20, 0), Vector3(span, 160, span))
			chunk.gi_mode = GeometryInstance3D.GI_MODE_STATIC
			add_child(chunk)
	var shape := HeightMapShape3D.new()
	shape.map_width = SIZE
	shape.map_depth = SIZE
	shape.map_data = heights
	var body := StaticBody3D.new()
	body.name = "Ground"
	var collision := CollisionShape3D.new()
	collision.shape = shape
	body.add_child(collision)
	add_child(body)


## A flat grid with a skirt ring (UV2.x == 0) that hides the seam to the far terrain.
func _grid_mesh(n: int) -> ArrayMesh:
	var w := n + 3
	var v := PackedVector3Array()
	var uv2 := PackedVector2Array()
	var normals := PackedVector3Array()
	for j in w:
		for i in w:
			v.append(Vector3(clampi(i - 1, 0, n), 0, clampi(j - 1, 0, n)))
			uv2.append(Vector2(0.0 if i == 0 or j == 0 or i == w - 1 or j == w - 1 else 1.0, 0.0))
			normals.append(Vector3.UP)
	var index := PackedInt32Array()
	for j in w - 1:
		for i in w - 1:
			var a := j * w + i
			index.append_array([a, a + 1, a + w, a + 1, a + w + 1, a + w])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = v
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TEX_UV2] = uv2
	arrays[Mesh.ARRAY_INDEX] = index
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


func _build_far() -> void:
	var h := _raw("far.bin").to_float32_array()
	var n := 193
	var step := 32.0
	var v := PackedVector3Array()
	var normals := PackedVector3Array()
	v.resize(n * n)
	normals.resize(n * n)
	for j in n:
		for i in n:
			var k := j * n + i
			v[k] = Vector3((i - 96) * step, h[k], (j - 96) * step)
			normals[k] = Vector3(
				h[j * n + maxi(i - 1, 0)] - h[j * n + mini(i + 1, n - 1)], step * 2.0,
				h[maxi(j - 1, 0) * n + i] - h[mini(j + 1, n - 1) * n + i]
			).normalized()
	var index := PackedInt32Array()
	for j in n - 1:
		for i in n - 1:
			if i >= 88 and i < 104 and j >= 88 and j < 104:
				continue
			var a := j * n + i
			index.append_array([a, a + 1, a + n, a + 1, a + n + 1, a + n])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = v
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_INDEX] = index
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var far := MeshInstance3D.new()
	far.name = "Far country"
	far.mesh = mesh
	far.material_override = _terrain_material(true)
	far.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(far)


func _build_water() -> void:
	var plane := PlaneMesh.new()
	plane.size = Vector2(6400, 6400)
	var m := materials.shader("water")
	m.set_shader_parameter("height_tex", _textures.height_tex)
	m.set_shader_parameter("shallow", Color(String(theme.water[0])))
	m.set_shader_parameter("deep", Color(String(theme.water[1])))
	m.set_shader_parameter("chop", float(theme.chop))
	m.set_shader_parameter("level", water_level)
	m.set_shader_parameter("depth_range", 3.5 if data.kit in ["tulpen", "kasumi"] else 7.0)
	m.set_shader_parameter("shore_foam", 0.35 if data.kit in ["tulpen", "kasumi", "tamrit"] else 1.0)
	var water := MeshInstance3D.new()
	water.name = "Water"
	water.mesh = plane
	water.material_override = m
	water.position.y = water_level
	water.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(water)


# ------------------------------------------------- walls, bridges, collision

func _build_extras() -> void:
	var bytes := _raw("extras.bin")
	var mesh := ArrayMesh.new()
	var names := []
	for mat: String in data.extras:
		var e: Array = data.extras[mat]
		var count := int(e[1])
		var f := bytes.slice(int(e[0]), int(e[0]) + count * 48).to_float32_array()
		var index := bytes.slice(int(e[0]) + count * 48, int(e[0]) + count * 48 + int(e[2]) * 4).to_int32_array()
		var v := PackedVector3Array()
		var n := PackedVector3Array()
		var uv := PackedVector2Array()
		var c := PackedColorArray()
		v.resize(count)
		n.resize(count)
		uv.resize(count)
		c.resize(count)
		for i in count:
			var k := i * 12
			v[i] = Vector3(f[k], f[k + 1], f[k + 2])
			n[i] = Vector3(f[k + 3], f[k + 4], f[k + 5])
			uv[i] = Vector2(f[k + 6], f[k + 7])
			c[i] = Color(f[k + 8], f[k + 9], f[k + 10], f[k + 11])
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = v
		arrays[Mesh.ARRAY_NORMAL] = n
		arrays[Mesh.ARRAY_TEX_UV] = uv
		arrays[Mesh.ARRAY_COLOR] = c
		arrays[Mesh.ARRAY_INDEX] = index
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		mesh.surface_set_material(mesh.get_surface_count() - 1, materials.get_material(mat))
		names.append(mat)
	if mesh.get_surface_count() == 0:
		return
	# Tangents are needed for the painted normal maps.
	var tool := ArrayMesh.new()
	for s in mesh.get_surface_count():
		var st := SurfaceTool.new()
		st.create_from(mesh, s)
		st.generate_tangents()
		st.commit(tool)
		tool.surface_set_material(s, materials.get_material(names[s]))
	var node := MeshInstance3D.new()
	node.name = "Walls and bridges"
	node.mesh = tool
	add_child(node)


func _build_colliders() -> void:
	var obstacles := StaticBody3D.new()
	obstacles.name = "Obstacles"
	obstacles.add_to_group("obstacle")
	var list: Array = data.colliders
	for i in range(0, list.size(), 7):
		var box := BoxShape3D.new()
		box.size = Vector3(list[i + 4], list[i + 5], list[i + 6])
		var owner_id := obstacles.create_shape_owner(obstacles)
		obstacles.shape_owner_set_transform(owner_id, Transform3D(Basis(Vector3.UP, list[i + 3]), Vector3(list[i], list[i + 1], list[i + 2])))
		obstacles.shape_owner_add_shape(owner_id, box)
	add_child(obstacles)
	var deck_body := StaticBody3D.new()
	deck_body.name = "Bridge decks"
	for deck: Dictionary in data.decks:
		var faces := PackedVector3Array()
		var pts: Array = deck.points
		var left := PackedVector3Array()
		var right := PackedVector3Array()
		for i in pts.size():
			var p := Vector3(pts[i][0], pts[i][1], pts[i][2])
			var q: Array = pts[mini(i + 1, pts.size() - 1)]
			var o: Array = pts[maxi(i - 1, 0)]
			var t := Vector3(q[0] - o[0], 0, q[2] - o[2]).normalized()
			var side := Vector3(-t.z, 0, t.x) * float(deck.half)
			left.append(p - side)
			right.append(p + side)
		for i in pts.size() - 1:
			faces.append_array([left[i], left[i + 1], right[i], right[i], left[i + 1], right[i + 1]])
		var shape := ConcavePolygonShape3D.new()
		shape.backface_collision = true
		shape.set_faces(faces)
		var node := CollisionShape3D.new()
		node.shape = shape
		deck_body.add_child(node)
	add_child(deck_body)


func _build_navigation() -> void:
	var points: Array = data.nav.points
	var edges: Array = data.nav.edges
	@warning_ignore("integer_division")
	_nav.reserve_space(points.size() / 3)
	@warning_ignore("integer_division")
	for i in points.size() / 3:
		_nav.add_point(i, Vector3(points[i * 3], points[i * 3 + 1], points[i * 3 + 2]))
	for i in range(0, edges.size(), 2):
		_nav.connect_points(int(edges[i]), int(edges[i + 1]))


# ---------------------------------------------------------------- instances

func kit_mesh(key: String) -> ArrayMesh:
	var parts := key.split("/")
	if not _kits.has(parts[0]):
		var meshes := {}
		var scene := (load(KIT_DIR + parts[0] + ".glb") as PackedScene).instantiate()
		for node in scene.find_children("*", "MeshInstance3D", true, false):
			meshes[String(node.name)] = node.mesh
		scene.free()
		_kits[parts[0]] = meshes
	var mesh: ArrayMesh = _kits[parts[0]].get(parts[1])
	if mesh == null:
		push_error("Missing kit mesh " + key)
		return ArrayMesh.new()
	var kind := parts[1].trim_suffix("_far").rstrip("0123456789").trim_suffix("_") if parts[0] == "flora" else ""
	for s in mesh.get_surface_count():
		var current := mesh.surface_get_material(s)
		mesh.surface_set_material(s, materials.get_material(current.resource_name if current else "paint", kind))
	return mesh


func _build_instances() -> void:
	var f := _raw("instances.bin").to_float32_array()
	var keys: Array = data.instances.keys()
	var done := 0
	for key: String in keys:
		var at := int(data.instances[key][0])
		var count := int(data.instances[key][1])
		var flora := key.begins_with("flora/")
		var small := key.begins_with("props/") or "vending" in key or "lantern" in key
		var cell := 64.0 if flora or small else 128.0
		var cells := {}
		for i in count:
			var k := (at + i) * 11
			var id := Vector2i(floori(f[k] / cell), floori(f[k + 2] / cell))
			if not cells.has(id):
				cells[id] = PackedInt32Array()
			cells[id].append(k)
		var mesh := kit_mesh(key)
		var tree := flora and not ("bush" in key or "vine" in key)
		var far_mesh := kit_mesh(key + "_far") if tree else null
		for id: Vector2i in cells:
			var origin := Vector3((id.x + 0.5) * cell, 0, (id.y + 0.5) * cell)
			var node := _multi(mesh, cells[id], f, origin)
			if tree:
				node.visibility_range_end = FLORA_SWAP
				var lod := _multi(far_mesh, cells[id], f, origin)
				lod.visibility_range_begin = FLORA_SWAP
				lod.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
			elif flora:
				node.visibility_range_end = 150.0
				node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			elif small and not ("rock" in key):
				node.visibility_range_end = 170.0
			elif theme.has("shadow_boxes") and ("/house_" in key or "/shop_" in key):
				node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				_multi(_wall_box(mesh), cells[id], f, origin).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		if key == "tulpen/windmill":
			for i in count:
				var k := (at + i) * 11
				var sails := MeshInstance3D.new()
				sails.mesh = kit_mesh("tulpen/windmill_sails")
				var basis := Basis(Vector3.UP, f[k + 3])
				sails.transform = Transform3D(basis, Vector3(f[k], f[k + 1], f[k + 2]) + basis * Vector3(0, 13.5, 4.0))
				add_child(sails)
				spinners.append(sails)
		done += 1
		if done % 12 == 0:
			await _step(0.4 + 0.5 * done / keys.size())


## A plain box just inside a house's walls. In tightly packed towns it stands in for
## the detailed house in the shadow passes, where shutters and flower boxes are lost anyway.
func _wall_box(house: ArrayMesh) -> Mesh:
	var walls := AABB()
	for s in house.get_surface_count():
		if house.surface_get_material(s).resource_name == "wall":
			for v: Vector3 in house.surface_get_arrays(s)[Mesh.ARRAY_VERTEX]:
				walls = walls.expand(v) if walls.has_volume() or walls.size != Vector3.ZERO else AABB(v, Vector3.ONE * 0.001)
	walls = walls.grow(-0.06)
	var tool := SurfaceTool.new()
	var box := BoxMesh.new()
	box.size = walls.size
	tool.append_from(box, 0, Transform3D(Basis(), walls.get_center()))
	return tool.commit()


func _multi(mesh: Mesh, rows: PackedInt32Array, f: PackedFloat32Array, origin: Vector3) -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = mesh
	mm.instance_count = rows.size()
	for i in rows.size():
		var k := rows[i]
		var basis := Basis(Vector3.UP, f[k + 3]).scaled_local(Vector3(f[k + 4], f[k + 5], f[k + 4]))
		mm.set_instance_transform(i, Transform3D(basis, Vector3(f[k], f[k + 1], f[k + 2]) - origin))
		mm.set_instance_custom_data(i, Color(f[k + 7], f[k + 8], f[k + 9], f[k + 10]))
	var node := MultiMeshInstance3D.new()
	node.multimesh = mm
	node.position = origin
	node.gi_mode = GeometryInstance3D.GI_MODE_STATIC
	add_child(node)
	return node


# -------------------------------------------------------------------- grass

func _build_grass() -> void:
	if theme.has("lush") and float(theme.lush) == 0.0 and float(theme.get("snow", 0.0)) > 0.5:
		_grass_layer("tuft", 0.62, 62.0, 0.0, 0.34)
		return
	_grass_layer("tuft", 0.30, 60.0, 0.0, 0.40)
	_grass_layer("tuft", 0.95, 200.0, 26.0, 0.72)
	_flower_layer()


## Instances only carry a cell offset; the shader wraps them around the rider.
func _grass_layer(mesh_name: String, spacing: float, extent: float, inner: float, blade: float) -> void:
	var m := _ground_shader("grass")
	m.set_shader_parameter("extent", extent)
	m.set_shader_parameter("inner", inner)
	m.set_shader_parameter("blade", blade)
	m.set_shader_parameter("tip_light", float(theme.get("tip_light", 1.45)))
	var mesh: Mesh = kit_mesh("flora/" + mesh_name)
	var node := _carpet(mesh, spacing, extent)
	node.material_override = m
	blade_layers.append(node)


func _flower_layer() -> void:
	# A crop other than tulips gets its own carpet; tulips then only grow wild.
	var crop := String(theme.get("crop", "tulip"))
	_flower_carpet("tulip", 0.30 if theme.has("field") and crop == "tulip" else 0.42, 1.0 if crop == "tulip" else 0.0, 1.0)
	if crop != "tulip":
		_flower_carpet(crop, 0.27, 1.0, 0.0)


func _flower_carpet(plant: String, spacing: float, in_fields: float, in_wild: float) -> void:
	var mesh := kit_mesh("flora/" + plant).duplicate() as ArrayMesh
	for s in mesh.get_surface_count():
		var m := _ground_shader("flowers")
		m.set_shader_parameter("extent", 60.0)
		m.set_shader_parameter("petals", mesh.surface_get_material(s).resource_name == "petal")
		m.set_shader_parameter("in_fields", in_fields)
		m.set_shader_parameter("in_wild", in_wild)
		m.set_shader_parameter("wild_a", Color(String(theme.wild[0])))
		m.set_shader_parameter("wild_b", Color(String(theme.wild[1])))
		mesh.surface_set_material(s, m)
	blade_layers.append(_carpet(mesh, spacing, 60.0))


func _carpet(mesh: Mesh, spacing: float, extent: float) -> MultiMeshInstance3D:
	var n := int(extent / spacing)
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = mesh
	mm.instance_count = n * n
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	var buffer := PackedFloat32Array()
	buffer.resize(n * n * 12)
	for j in n:
		for i in n:
			var k := (j * n + i) * 12
			buffer[k] = 1.0
			buffer[k + 5] = 1.0
			buffer[k + 10] = 1.0
			buffer[k + 3] = (i + rng.randf()) * spacing - extent * 0.5
			buffer[k + 11] = (j + rng.randf()) * spacing - extent * 0.5
	mm.buffer = buffer
	mm.custom_aabb = AABB(Vector3(-400, -50, -400), Vector3(800, 300, 800))
	var node := MultiMeshInstance3D.new()
	node.multimesh = mm
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	add_child(node)
	return node


# -------------------------------------------------------------------- signs

func _build_signs() -> void:
	var font := load("res://assets/fonts/CaveatBrush-Regular.ttf") as Font
	for shop: Dictionary in data.pickups:
		var label := Label3D.new()
		label.text = String(shop.name)
		label.font = font
		label.font_size = 96
		label.outline_size = 0
		label.modulate = Color("4a2e22")
		var width := font.get_string_size(label.text, HORIZONTAL_ALIGNMENT_LEFT, -1, 96).x
		label.pixel_size = minf(0.0042, (float(shop.width) - 0.5) / width)
		label.position = Vector3(shop.sign[0], shop.sign[1], shop.sign[2])
		label.rotation.y = float(shop.yaw)
		label.double_sided = false
		label.alpha_cut = Label3D.ALPHA_CUT_DISCARD
		label.shaded = true
		label.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
		add_child(label)


func _process(delta: float) -> void:
	for sails in spinners:
		sails.rotate_object_local(Vector3.BACK, delta * 0.42)
