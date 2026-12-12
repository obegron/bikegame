extends RefCounted

# Merge overlapping leaf clusters into the existing MultiMesh surface.
static func add_clusters(vertices: PackedVector3Array, normals: PackedVector3Array,
		indices: PackedInt32Array, variant: String) -> void:
	var bounds := AABB(vertices[0], Vector3.ZERO)
	for v in vertices:
		bounds = bounds.expand(v)
	var shrub := variant.begins_with("bush")
	var count := 4 if shrub else (8 if variant == "tree_cherry" else 6)
	var ball := SphereMesh.new()
	ball.radius = 1.0
	ball.height = 2.0
	ball.radial_segments = 7
	ball.rings = 4
	var arrays := ball.get_mesh_arrays()
	for i in count:
		var angle := i * TAU / count
		var height := 0.41 + 0.17 * sin(i * 2.4)
		var center := bounds.position + bounds.size * Vector3(
			0.5 + cos(angle) * 0.324, maxf(0.36, height) if shrub else height,
			0.5 + sin(angle) * 0.324)
		var radii := bounds.size * Vector3(0.27, 0.32, 0.27) * (0.9 + 0.12 * cos(i * 4.1))
		var offset := vertices.size()
		for point: Vector3 in arrays[Mesh.ARRAY_VERTEX]:
			vertices.append(center + point * radii)
			normals.append((point / radii).normalized())
		for index: int in arrays[Mesh.ARRAY_INDEX]:
			indices.append(offset + index)


# Build the ridged palm trunk and the tapered, fluted cypress from horizontal rings.
static func profile(trunk: bool) -> ArrayMesh:
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rings: Array[Vector2] = []
	if trunk:
		for i in 16:
			var radius := 0.37 - i * 0.01
			rings.append(Vector2(0.36 * i, radius))
			rings.append(Vector2(0.36 * i + 0.27, radius + 0.048))
		rings.append(Vector2(5.83, 0.18))
	else:
		rings = [Vector2(0, 0.02), Vector2(0.04, 0.61), Vector2(0.14, 0.88),
			Vector2(0.29, 0.95), Vector2(0.48, 0.87), Vector2(0.64, 0.73),
			Vector2(0.82, 0.49), Vector2(0.96, 0.22), Vector2(1, 0.01)]
	const SIDES := 16
	for j in rings.size():
		var h := rings[j].x
		for i in SIDES:
			var angle := TAU * i / SIDES
			var radius := rings[j].y
			if not trunk:
				radius *= 1.0 + 0.095 * cos(i * PI) + 0.055 * sin(i * 2.7 + j)
			var color := Color("886046").lerp(Color("cca073"), 0.22 + 0.43 * (j % 2))
			if not trunk:
				color = Color("164638").lerp(Color("55995c"), h * 0.84 + 0.13 * (i % 2))
			surface.set_color(color)
			surface.add_vertex(Vector3(cos(angle) * radius, h, sin(angle) * radius))
			if j > 0:
				var a := (j - 1) * SIDES + i
				var b := (j - 1) * SIDES + (i + 1) % SIDES
				for index in [a, b, a + SIDES, b, b + SIDES, a + SIDES]:
					surface.add_index(index)
	surface.generate_normals()
	return surface.commit()


static func palm_crown() -> ArrayMesh:
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	# Two offset whorls. Each blade folds along a central rib and splits at the edges.
	for leaf in 15:
		var upper := leaf >= 9
		var angle := TAU * (leaf - 9) / 6.0 + 0.31 if upper else TAU * leaf / 9.0
		var outward := Vector3(cos(angle), 0, sin(angle))
		var across := outward.cross(Vector3.UP)
		var length := (2.43 if upper else 3.43) + 0.24 * sin(leaf * 2.0)
		var rise := (1.22 if upper else -0.91) + 0.26 * cos(leaf * 3.1)
		var base := Color("187356") if upper else Color("105846")
		var tip := Color("94cf56") if upper else Color("46ac65")
		for j in 17:
			var t := float(j) / 16.0
			var rib := outward * length * t + Vector3.UP * (rise * t + 3.7 * t * (1.0 - t))
			var width := 0.52 * pow(maxf(0, sin(t * PI)), 0.62) + 0.012
			if j % 2 == 0 and j > 3:
				width *= 0.61
			for side in [-1, 0, 1]:
				surface.set_color(base.lerp(tip, t * 0.76 + (0.2 if side == 0 else 0.0)))
				surface.add_vertex(rib + width * (across * side + (outward * 0.42 - Vector3.UP * 0.46) * absf(side)))
			if j > 0:
				for side in 2:
					var a := leaf * 51 + (j - 1) * 3 + side
					for index in [a, a + 3, a + 1, a + 1, a + 3, a + 4]:
						surface.add_index(index)
	surface.generate_normals()
	return surface.commit()
