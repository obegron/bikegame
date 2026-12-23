extends Control
## Round, heading-up map: the painted plan of the town, the route ahead and the goal.

const Catalog := preload("res://src/postcard/catalog.gd")
const REACH := 82.0
const SIDES := 56

var ride: Node
var plan: Texture2D


func setup(game: Node) -> void:
	ride = game
	plan = load("res://levels/%s/map.png" % game.world.level_id)


func _process(_delta: float) -> void:
	if ride != null and is_visible_in_tree():
		queue_redraw()


func _draw() -> void:
	if ride == null or not ride.is_ready:
		return
	var c := size * 0.5
	var r := minf(c.x, c.y) - 6.0
	var at: Vector3 = ride.player.global_position
	var here := Vector2(at.x, at.z)
	var heading: float = ride.player.global_rotation.y
	draw_circle(c + Vector2(0, 5), r + 6.0, Color(0.12, 0.06, 0.04, 0.22), true, -1.0, true)
	draw_circle(c, r + 5.0, Catalog.PAPER, true, -1.0, true)
	var points := PackedVector2Array()
	var uvs := PackedVector2Array()
	for i in SIDES:
		var d := Vector2.from_angle(TAU * i / SIDES)
		points.append(c + d * r)
		# Screen to world undoes the heading-up turn applied by to_map().
		uvs.append((here + d.rotated(-heading) * REACH + Vector2(256, 256)) / 512.0)
	draw_polygon(points, PackedColorArray([Color.WHITE]), uvs, plan)
	var goal: Dictionary = ride.objective()
	if not goal.is_empty():
		var tint: Color = Catalog.MINT.lightened(0.15) if goal.dropoff else Catalog.GOLD
		var trail := PackedVector2Array([c])
		for p: Vector3 in ride.route_ahead:
			var q := to_map(p, here, heading, r)
			if q.length() > r - 3.0:
				trail.append(c + q.limit_length(r - 3.0))
				break
			trail.append(c + q)
		if trail.size() > 2:
			trail.remove_at(1)
			draw_polyline(trail, Catalog.INK, 8.0, true)
			draw_polyline(trail, tint, 4.0, true)
		var pin := c + to_map(goal.position, here, heading, r).limit_length(r - 4.0)
		draw_circle(pin, 10.0, Catalog.INK, true, -1.0, true)
		draw_circle(pin, 6.0, tint, true, -1.0, true)
	var north := c + Vector2(0, -r + 2.0).rotated(heading)
	draw_circle(north, 9.0, Catalog.PAPER, true, -1.0, true)
	var font := Catalog.body_font(900)
	draw_string(font, north + Vector2(-5, 5), "N", HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Catalog.CORAL)
	var arrow := PackedVector2Array([c + Vector2(0, -11), c + Vector2(8, 9), c + Vector2(0, 5), c + Vector2(-8, 9)])
	draw_colored_polygon(arrow, Catalog.INK)
	arrow.append(arrow[0])
	draw_polyline(arrow, Catalog.PAPER, 2.0, true)


static func to_map(p: Vector3, here: Vector2, heading: float, radius: float) -> Vector2:
	return (Vector2(p.x, p.z) - here).rotated(heading) * radius / REACH
