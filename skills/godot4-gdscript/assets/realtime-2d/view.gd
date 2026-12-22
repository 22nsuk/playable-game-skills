extends Node2D

const INK := Color("302349")
const CREAM := Color("fff4cc")
const RED := Color("ec3c48")
const MINT := Color("a2f29b")

@onready var game := get_parent()


func _draw() -> void:
	_draw_valley()
	for ledge in game.LEDGES:
		_draw_ledge(ledge)
	var pole: Vector2 = game.get_node("Flag").position
	draw_line(pole + Vector2(0, 42), pole - Vector2(0, 42), INK, 5)
	draw_circle(pole - Vector2(0, 42), 6, CREAM)
	draw_colored_polygon(PackedVector2Array([
		pole + Vector2(0, -35), pole + Vector2(55, -17), pole
	]), RED)
	draw_circle(pole + Vector2(15, -18), 7, CREAM)
	_draw_runner()
	_draw_hud()


func _draw_valley() -> void:
	for y in range(0, 540, 3):
		var sky := Color("eb6776").lerp(Color("ffdb91"), minf(y / 300.0, 1))
		draw_rect(Rect2(0, y, 960, 3), sky)
	draw_circle(Vector2(641, 159), 83, Color("ffda9666"))
	draw_circle(Vector2(641, 159), 68, CREAM)
	for cloud in [Vector2(65, 161), Vector2(468, 111), Vector2(729, 179)]:
		draw_line(cloud, cloud + Vector2(127, 0), CREAM, 3)
		draw_arc(cloud + Vector2(58, 0), 19, PI, TAU, 20, CREAM, 3)
		draw_arc(cloud + Vector2(89, 0), 12, PI, TAU, 16, CREAM, 3)
	for layer in range(3):
		var ridge := PackedVector2Array([Vector2(0, 540)])
		for x in range(0, 961, 40):
			var y := 253 + 74 * layer + sin(x * 0.022 + layer) * 27
			ridge.append(Vector2(x, y + cos(x * 0.011 - layer) * 50))
		ridge.append(Vector2(960, 540))
		draw_colored_polygon(ridge, [Color("ed8a75"), Color("bc5a70"), Color("713b65")][layer])


func _draw_ledge(ledge: Rect2) -> void:
	draw_set_transform(ledge.position)
	var width := int(ledge.size.x)
	draw_rect(Rect2(Vector2.ZERO, ledge.size), INK)
	for x in range(12, width - 8, 18):
		draw_line(Vector2(x, 8), Vector2(x, 42 + x % 49), Color("50355d"), 13)
		draw_line(Vector2(x, 3), Vector2(x, 15 + x % 17), Color("25817d"), 12)
		draw_circle(Vector2(x, 5), 8, MINT)
	draw_rect(Rect2(0, 0, width, 15), Color("36b996"))
	draw_rect(Rect2(0, 0, width, 7), MINT)
	draw_set_transform(Vector2.ZERO)


func _draw_runner() -> void:
	var body: CharacterBody2D = game.runner
	var step := sin(game.stride) * 4 if body.is_on_floor() else 5.0
	draw_set_transform(body.position, 0, Vector2(game.facing, 1))
	# Windblown scarf, alternating feet and tilted ears.
	draw_line(Vector2(-8, 3), Vector2(-33, -4 + step), RED, 8)
	for side in [-1, 1]:
		draw_circle(Vector2(side * (7 + step), 13), 5, Color.WHITE)
		var tip := Vector2(side * 8 - 7, -32 + side * step)
		draw_line(Vector2(side * 6, -10), tip, Color.WHITE, 9)
		draw_circle(tip, 4.5, Color.WHITE)
		draw_line(Vector2(side * 6, -14), tip, Color("ffa6a0"), 3)
	draw_circle(Vector2(0, 5), 12, Color.WHITE)
	draw_circle(Vector2(0, -5), 15, Color.WHITE)
	draw_circle(Vector2(8, -8), 2.6, INK)
	draw_circle(Vector2(3, -4), 2.5, Color("ffa6a0"))
	draw_line(Vector2(-14, 4), Vector2(12, 4), RED, 6)
	draw_set_transform(Vector2.ZERO)


func _draw_hud() -> void:
	draw_string(ThemeDB.fallback_font, Vector2(26, 45), "SUNSKIP", HORIZONTAL_ALIGNMENT_LEFT, -1, 29, INK)
	draw_string(ThemeDB.fallback_font, Vector2(26, 70), "Reach the sun flag", HORIZONTAL_ALIGNMENT_LEFT, -1, 18, INK)
	draw_rect(Rect2(0, 488, 960, 52), INK)
	var keys := "A / D  or  arrows   Move          Space   Jump          P   Pause          R   Retry"
	draw_string(ThemeDB.fallback_font, Vector2(0, 521), keys, HORIZONTAL_ALIGNMENT_CENTER, 960, 18, CREAM)
	if game.state != game.State.RUNNING:
		var message: String = ["", "Paused   /   P to resume", "Missed!   /   R to retry",
			"Flag reached!   /   R to replay"][game.state]
		draw_rect(Rect2(280, 100, 400, 70), INK)
		draw_string(ThemeDB.fallback_font, Vector2(280, 144), message, HORIZONTAL_ALIGNMENT_CENTER, 400, 25, CREAM)
