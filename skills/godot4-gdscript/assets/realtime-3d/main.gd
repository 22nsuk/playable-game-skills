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
var reached_sun := false


func _ready() -> void:
	$Lagoon.island(START, 2.1)
	$Lagoon.island(MIDDLE, 1.8)
	$Lagoon.island(FINISH, 2.1)
	if DisplayServer.get_name() != "headless":
		$Lagoon.decorate(fox, $Sun)
	$Sun.position = FINISH + Vector3.UP
	$Sun.body_entered.connect(_on_sun_entered)
	restart()


func restart() -> void:
	reached_sun = false
	fox.position = START + Vector3.UP * 0.02
	fox.velocity = Vector3.ZERO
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
	elif event.is_action_pressed("jump") and phase == Phase.PLAY and fox.is_on_floor():
		jump_requested = true


func _physics_process(delta: float) -> void:
	if phase != Phase.PLAY:
		return
	if reached_sun:
		set_phase(Phase.WON)
		return
	var stick := Input.get_vector("left", "right", "forward", "back")
	fox.velocity.x = stick.x * SPEED
	fox.velocity.z = stick.y * SPEED
	if stick != Vector2.ZERO:
		fox.rotation.y = atan2(stick.x, stick.y)
	fox.velocity.y -= GRAVITY * delta
	if jump_requested:
		fox.velocity.y = JUMP
		jump_requested = false
	fox.move_and_slide()
	if fox.position.y < -1.45:
		set_phase(Phase.SPLASH)


func _on_sun_entered(body: Node3D) -> void:
	# A contact during pause belongs to this attempt only.
	if body == fox:
		reached_sun = true
