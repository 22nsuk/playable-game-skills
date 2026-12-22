extends Node2D

enum State { RUNNING, PAUSED, FELL, WON }

const LEDGES := [
	Rect2(0, 380, 222, 160), Rect2(320, 316, 140, 224),
	Rect2(580, 355, 114, 185), Rect2(790, 286, 170, 254)
]
const START := Vector2(76, 362)
const SPEED := 270.0
const GRAVITY := 1400.0
const JUMP_SPEED := 560.0

@onready var runner: CharacterBody2D = $Runner
var state := State.RUNNING
var jump_requested := false
var awaiting_spawn_floor := true
var goal_query := PhysicsShapeQueryParameters2D.new()
var facing := 1
var stride := 0.0


func _ready() -> void:
	goal_query.shape = $Runner/CollisionShape2D.shape
	goal_query.collide_with_areas = true
	goal_query.collide_with_bodies = false
	goal_query.collision_mask = $Flag.collision_layer
	# Draw and collide against the same rectangles.
	for ledge in LEDGES:
		var floor_body := StaticBody2D.new()
		var collider := CollisionShape2D.new()
		var shape := RectangleShape2D.new()
		shape.size = ledge.size
		collider.shape = shape
		floor_body.position = ledge.get_center()
		floor_body.add_child(collider)
		add_child(floor_body)
	_restart()


func _restart() -> void:
	state = State.RUNNING
	runner.position = START
	runner.velocity = Vector2.ZERO
	facing = 1
	stride = 0.0
	jump_requested = false
	awaiting_spawn_floor = true
	$View.queue_redraw()


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("retry"):
		_restart()
	elif event.is_action_pressed("pause") and state in [State.RUNNING, State.PAUSED]:
		state = State.PAUSED if state == State.RUNNING else State.RUNNING
		jump_requested = false
		$View.queue_redraw()
	elif event.is_action_pressed("jump") and state == State.RUNNING:
		jump_requested = true


# Query the current pose. Area signals and overlap lists can still describe a previous attempt.
func at_goal() -> bool:
	goal_query.transform = $Runner/CollisionShape2D.global_transform
	for hit in get_world_2d().direct_space_state.intersect_shape(goal_query):
		if hit.collider == $Flag:
			return true
	return false


func _physics_process(delta: float) -> void:
	if state != State.RUNNING:
		return
	if at_goal():
		state = State.WON
		$View.queue_redraw()
		return
	runner.velocity.x = Input.get_axis("move_left", "move_right") * SPEED
	runner.velocity.y += GRAVITY * delta
	# After a teleport, is_on_floor() still describes the previous move.
	if jump_requested and not awaiting_spawn_floor:
		jump_requested = false
		if runner.is_on_floor():
			runner.velocity.y = -JUMP_SPEED
	runner.move_and_slide()
	if runner.is_on_floor():
		awaiting_spawn_floor = false
	runner.position.x = clampf(runner.position.x, 16, 944)
	if runner.velocity.x != 0:
		facing = 1 if runner.velocity.x > 0 else -1
		stride += delta * 18.0
	if runner.position.y > 564:
		state = State.FELL
	$View.queue_redraw()
