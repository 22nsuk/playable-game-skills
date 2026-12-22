extends Control

const Voyage := preload("res://voyage.gd")
const ORIGIN := Vector2(403, 148)
const STEP := 78.0
const INK := Color("0a1d32")
const FOAM := Color("e5faf0")
const MINT := Color("77e4c3")
const GOLD := Color("ffca70")
const CORAL := Color("ff8668")
const MOVES := {
	"ui_left": Vector2i.LEFT, "ui_right": Vector2i.RIGHT,
	"ui_up": Vector2i.UP, "ui_down": Vector2i.DOWN,
}

var voyage := Voyage.new()
var blocked := false


func _unhandled_key_input(event: InputEvent) -> void:
	if not event.is_pressed() or event.is_echo():
		return
	if event is InputEventKey and event.keycode == KEY_R:
		voyage = Voyage.new()
		blocked = false
	else:
		var step := Vector2i.ZERO
		for action in MOVES:
			if event.is_action_pressed(action):
				step = MOVES[action]
				break
		if step == Vector2i.ZERO:
			return
		blocked = not voyage.sail(step)
	get_viewport().set_input_as_handled()
	queue_redraw()


func label_at(x: float, y: float, words: String, size: int, color: Color) -> void:
	draw_string(ThemeDB.fallback_font, Vector2(x, y), words, HORIZONTAL_ALIGNMENT_LEFT, -1, size, color)


func lantern(p: Vector2) -> void:
	draw_circle(p, 28, Color("ffc05a18"))
	draw_circle(p, 19, Color("ffc05a36"))
	draw_arc(p + Vector2(0, -9), 6, PI, TAU, 12, GOLD, 2, true)
	draw_rect(Rect2(p - Vector2(8, 10), Vector2(16, 20)), GOLD)
	draw_rect(Rect2(p - Vector2(4, 7), Vector2(8, 14)), FOAM)
	for y in [-11, 11]:
		draw_line(p + Vector2(-11, y), p + Vector2(11, y), GOLD, 3)


func ferry(p: Vector2) -> void:
	draw_circle(p, 29, INK)
	draw_arc(p, 29, 0, TAU, 48, MINT, 2, true)
	draw_colored_polygon(PackedVector2Array([p + Vector2(-20, 6), p + Vector2(20, 6),
		p + Vector2(12, 15), p + Vector2(-12, 15)]), CORAL)
	draw_colored_polygon(PackedVector2Array([p + Vector2(-2, -20), p + Vector2(-2, 3),
		p + Vector2(-17, 3)]), FOAM)
	draw_colored_polygon(PackedVector2Array([p + Vector2(2, -14), p + Vector2(14, 3),
		p + Vector2(2, 3)]), GOLD)


func coast(p: Vector2) -> void:
	draw_circle(p + Vector2(0, 3), 24, Color("386779"))
	draw_circle(p, 23, Color("132737"))
	for offset in [Vector2(-8, 3), Vector2(6, -4)]:
		var top: Vector2 = p + offset
		draw_colored_polygon(PackedVector2Array([top + Vector2(-10, 9), top + Vector2(0, -11),
			top + Vector2(10, 9)]), Color("749398"))


func draw_chart() -> void:
	for y in Voyage.SIZE.y:
		for x in Voyage.SIZE.x:
			var cell := Vector2i(x, y)
			var p := ORIGIN + Vector2(cell) * STEP
			var water := Color("164659") if (x + y) % 2 else Color("194e60")
			draw_rect(Rect2(p - Vector2(37, 37), Vector2(74, 74)), water)
			if cell in Voyage.REEFS:
				coast(p)
			elif cell == Voyage.PORT:
				var color := MINT if voyage.collected == Voyage.LIGHTS.size() else Color("8ba6aa")
				draw_arc(p, 27, 0, TAU, 40, color, 2, true)
				draw_line(p + Vector2(-6, 14), p + Vector2(-6, -14), color, 3)
				draw_rect(Rect2(p + Vector2(-5, -14), Vector2(18, 12)), color)
			elif cell in Voyage.LIGHTS and cell not in voyage.wake and cell != voyage.boat:
				lantern(p)
			else:
				draw_circle(p, 2.5, Color("448191"))
	var last := ORIGIN + Vector2(voyage.boat) * STEP
	for i in range(voyage.wake.size() - 1, -1, -1):
		var stop := ORIGIN + Vector2(voyage.wake[i]) * STEP
		draw_dashed_line(last, stop, MINT, 3, 7)
		draw_circle(stop, 6, MINT)
		last = stop
	ferry(ORIGIN + Vector2(voyage.boat) * STEP)


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), INK)
	draw_circle(Vector2(90, 101), 41, GOLD)
	draw_circle(Vector2(107, 88), 38, INK)
	for star in [Vector2(153, 114), Vector2(203, 62), Vector2(251, 95), Vector2(173, 82)]:
		draw_line(star - Vector2(4, 0), star + Vector2(4, 0), FOAM, 1)
		draw_line(star - Vector2(0, 4), star + Vector2(0, 4), FOAM, 1)
	label_at(46, 206, "Night Ferry", 44, FOAM)
	label_at(49, 258, "Gather all three lanterns.", 19, FOAM)
	label_at(49, 288, "Sail to the harbor flag.", 19, FOAM)
	label_at(49, 318, "Never cross your wake.", 19, FOAM)
	for i in Voyage.LIGHTS.size():
		var p := Vector2(68 + 59 * i, 381)
		if i < voyage.collected:
			lantern(p)
		else:
			draw_arc(p, 18, 0, TAU, 32, Color("487080"), 2, true)
	label_at(48, 461, "LANTERNS     %d / 3" % voyage.collected, 17, GOLD)
	label_at(366, 77, "M O O N R I S E    /    0 1", 15, MINT)
	draw_chart()
	var message := "Choose your course"
	if voyage.boat == Voyage.PORT:
		message = "Home safe!   R to sail again"
	elif voyage.stranded():
		message = "Stranded   /   R to retry"
	elif blocked:
		message = "Blocked   /   Try another direction"
	elif voyage.collected == Voyage.LIGHTS.size():
		message = "Harbor open   /   Sail to the flag"
	label_at(366, 551, message, 22, CORAL if voyage.stranded() or blocked else MINT)
	label_at(48, 551, "Arrows   Move      R   Restart", 17, FOAM)
