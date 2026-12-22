extends RefCounted

const SIZE := Vector2i(7, 5)
const START := Vector2i(0, 2)
const PORT := Vector2i(6, 2)
const REEFS := [Vector2i(1, 1), Vector2i(1, 3), Vector2i(3, 2), Vector2i(5, 1), Vector2i(5, 3)]
const LIGHTS := [Vector2i(2, 2), Vector2i(4, 0), Vector2i(4, 4)]
const DIRECTIONS := [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]

var boat := START
var wake: Array[Vector2i] = []
var collected := 0


func can_sail(step: Vector2i) -> bool:
	var next := boat + step
	return (boat != PORT and step in DIRECTIONS and Rect2i(Vector2i.ZERO, SIZE).has_point(next)
		and next not in REEFS and next not in wake
		and (next != PORT or collected == LIGHTS.size()))


func sail(step: Vector2i) -> bool:
	if not can_sail(step):
		return false
	wake.append(boat)
	boat += step
	if boat in LIGHTS:
		collected += 1
	return true


func stranded() -> bool:
	if boat == PORT:
		return false
	for direction in DIRECTIONS:
		if can_sail(direction):
			return false
	return true
