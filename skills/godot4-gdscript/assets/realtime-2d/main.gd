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
var reached_flag := false
var facing := 1
var stride := 0.0


func _ready() -> void:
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
	$Flag.body_entered.connect(_on_flag_entered)
	_restart()


func _on_flag_entered(body: Node2D) -> void:
	# Keep the contact even if paused on the arrival tick.
	if body == runner:
		reached_flag = true


func _restart() -> void:
	state = State.RUNNING
	runner.position = START
	runner.velocity = Vector2.ZERO
	facing = 1
	stride = 0.0
	jump_requested = false
	reached_flag = false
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


func _physics_process(delta: float) -> void:
	if state != State.RUNNING:
		return
	if reached_flag:
		state = State.WON
		$View.queue_redraw()
		return
	runner.velocity.x = Input.get_axis("move_left", "move_right") * SPEED
	runner.velocity.y += GRAVITY * delta
	if jump_requested and runner.is_on_floor():
		runner.velocity.y = -JUMP_SPEED
	jump_requested = false
	runner.move_and_slide()
	runner.position.x = clampf(runner.position.x, 16, 944)
	if runner.velocity.x != 0:
		facing = 1 if runner.velocity.x > 0 else -1
		stride += delta * 18.0
	if runner.position.y > 564:
		state = State.FELL
	$View.queue_redraw()
