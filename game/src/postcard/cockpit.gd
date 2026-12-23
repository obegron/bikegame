extends Node3D
## First-person handlebars, basket and hands. The parcel appears once it is picked up.

var parcel: Node3D
var loaded := false
var _parcel_tween: Tween


func _enter_tree() -> void:
	if has_node("SteeringPivot"):
		return
	position = Vector3(0, 0.115, -0.24)
	var pivot := Node3D.new()
	pivot.name = "SteeringPivot"
	pivot.transform = Transform3D(Basis(Vector3.RIGHT, deg_to_rad(-20.0)), Vector3(0, -0.545, -0.545))
	add_child(pivot)
	var scene := (load("res://assets/kits/bike.glb") as PackedScene).instantiate()
	for source: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
		var node := MeshInstance3D.new()
		node.name = String(source.name).capitalize()
		node.mesh = source.mesh
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		for s in node.mesh.get_surface_count():
			node.set_surface_override_material(s, _material(source.mesh.surface_get_material(s).resource_name))
		if source.name == &"frame":
			node.material_override = _metal(Color("a83f38"), 0.35, 0.32)
			node.add_to_group("bike_style_surface")
			add_child(node)
		else:
			node.transform = pivot.transform.affine_inverse()
			pivot.add_child(node)
		if source.name == &"parcel":
			parcel = node
			parcel.visible = false
	scene.free()


func set_loaded(value: bool) -> void:
	if parcel == null or loaded == value:
		return
	loaded = value
	if _parcel_tween:
		_parcel_tween.kill()
	parcel.visible = true
	var rest: Vector3 = (get_node("SteeringPivot") as Node3D).transform.affine_inverse().origin
	_parcel_tween = create_tween()
	if loaded:
		parcel.position = rest + Vector3(0, 0.28, 0)
		_parcel_tween.tween_property(parcel, "position", rest, 0.42).set_trans(Tween.TRANS_BOUNCE).set_ease(Tween.EASE_OUT)
	else:
		_parcel_tween.tween_property(parcel, "position", rest + Vector3(0, 0.4, -0.2), 0.22).set_ease(Tween.EASE_IN)
		_parcel_tween.tween_callback(func() -> void: parcel.visible = false)


func _metal(color: Color, metallic: float, rough: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.metallic = metallic
	m.roughness = rough
	return m


func _material(kind: String) -> Material:
	match kind:
		"chrome": return _metal(Color("d9dcda"), 0.75, 0.28)
		"brass": return _metal(Color("d9a441"), 0.8, 0.25)
	var painted := StandardMaterial3D.new()
	painted.vertex_color_use_as_albedo = true
	painted.vertex_color_is_srgb = false
	painted.roughness = 0.75
	if kind in ["knit", "planks"]:
		painted.albedo_texture = load("res://assets/paint/planks_a.png")
		painted.albedo_color = Color(1.9, 1.9, 1.9)
		painted.uv1_scale = Vector3(9, 9, 9)
		painted.roughness = 1.0
	elif kind == "glow":
		painted.emission_enabled = true
		painted.emission = Color("ffe9b8")
		painted.emission_energy_multiplier = 0.8
	return painted
