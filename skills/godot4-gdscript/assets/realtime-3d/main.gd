extends Node3D

enum Phase { PLAY, PAUSE, SPLASH, WON }
const MESSAGES := [
	"Foxglove Isles   /   Jump across to the golden sun",
	"Paused   /   P to resume",
	"Splash!   /   R to try again",
	"Sun caught!   /   R to play again",
]
const START := Vector3(-5, 0, 2)
const MIDDLE := Vector3(0, 0, 2)
const FINISH := Vector3(4, 0, -2)
const SPEED := 6.0
const JUMP := 8.5
const GRAVITY := 20.0

@onready var fox: CharacterBody3D = $Fox
var phase := Phase.PLAY
var jump_requested := false
var awaiting_spawn_floor := true
var goal_query := PhysicsShapeQueryParameters3D.new()


func _ready() -> void:
	goal_query.shape = $Fox/Shape.shape
	goal_query.collide_with_areas = true
	goal_query.collide_with_bodies = false
	goal_query.collision_mask = $Sun.collision_layer
	$Lagoon.island(START, 2.1)
	$Lagoon.island(MIDDLE, 1.8)
	$Lagoon.island(FINISH, 2.1)
	if DisplayServer.get_name() != "headless":
		$Lagoon.decorate(fox, $Sun)
	$Sun.position = FINISH + Vector3.UP
	restart()


func restart() -> void:
	fox.position = START
	fox.velocity = Vector3.ZERO
	awaiting_spawn_floor = true
	fox.rotation.y = PI / 5
	set_phase(Phase.PLAY)


func set_phase(next: Phase) -> void:
	phase = next
	jump_requested = false
	$HUD/Message.text = MESSAGES[phase]


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("retry"):
		restart()
	elif event.is_action_pressed("pause") and phase in [Phase.PLAY, Phase.PAUSE]:
		set_phase(Phase.PAUSE if phase == Phase.PLAY else Phase.PLAY)
	elif event.is_action_pressed("jump") and phase == Phase.PLAY:
		jump_requested = true


# Query the current pose. Area signals and overlap lists can still describe a previous attempt.
func at_goal() -> bool:
	goal_query.transform = $Fox/Shape.global_transform
	for hit in get_world_3d().direct_space_state.intersect_shape(goal_query):
		if hit.collider == $Sun:
			return true
	return false


func _physics_process(delta: float) -> void:
	if phase != Phase.PLAY:
		return
	if at_goal():
		set_phase(Phase.WON)
		return
	var stick := Input.get_vector("left", "right", "forward", "back")
	fox.velocity.x = stick.x * SPEED
	fox.velocity.z = stick.y * SPEED
	if stick != Vector2.ZERO:
		fox.rotation.y = atan2(stick.x, stick.y)
	fox.velocity.y -= GRAVITY * delta
	# After a teleport, is_on_floor() still describes the previous move.
	if jump_requested and not awaiting_spawn_floor:
		jump_requested = false
		if fox.is_on_floor():
			fox.velocity.y = JUMP
	fox.move_and_slide()
	if fox.is_on_floor():
		awaiting_spawn_floor = false
	if fox.position.y < -1.45:
		set_phase(Phase.SPLASH)
