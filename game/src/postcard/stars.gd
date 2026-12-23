extends Control
## Five drawn stars, so a rating never depends on a font having the glyph.

const Catalog := preload("res://src/postcard/catalog.gd")

var value := 5.0:
	set(v):
		value = v
		queue_redraw()


func _init() -> void:
	custom_minimum_size = Vector2(130, 26)


func _draw() -> void:
	for i in 5:
		var c := Vector2(13 + i * 26, 13)
		draw_colored_polygon(_star(c, 1.0), Color("dccbaa"))
		var part := clampf(value - i, 0.0, 1.0)
		if part > 0.05:
			draw_colored_polygon(_star(c, part), Catalog.GOLD)


func _star(c: Vector2, amount: float) -> PackedVector2Array:
	var out := PackedVector2Array()
	for k in 10:
		out.append(c + Vector2.UP.rotated(TAU * k / 10.0) * (12.0 if k % 2 == 0 else 5.4) * sqrt(amount))
	return out
