extends SceneTree

var game
var failed := false


func _initialize() -> void:
	run.call_deferred()


func _timeout() -> void:
	push_error("Timed out waiting for gameplay or rendering")
	quit(1)


func check(ok: bool, detail: String) -> void:
	if not ok:
		push_error(detail)
		failed = true


func key(code: Key, down: bool) -> void:
	var event := InputEventKey.new()
	event.keycode = code
	event.pressed = down
	# Old headless displays consume discrete keys before the unhandled stage.
	if DisplayServer.get_name() == "headless" and Engine.get_version_info().minor < 5 \
			and code in [KEY_P, KEY_R, KEY_SPACE]:
		root.push_unhandled_input(event)
		return
	Input.parse_input_event(event)
	Input.flush_buffered_events()


func tap(code: Key) -> void:
	key(code, true)
	key(code, false)


func ticks(count: int) -> void:
	for i in count:
		await physics_frame


func has_fox(frame: Image, at: Vector3) -> bool:
	# Project the red head into the stretched viewport.
	var point := root.get_camera_3d().unproject_position(at + Vector3.UP * 0.85)
	var pixel := Vector2i(point * Vector2(frame.get_size()) / root.get_visible_rect().size)
	if not Rect2i(Vector2i.ZERO, frame.get_size()).has_point(pixel):
		return false
	var color := frame.get_pixelv(pixel)
	return color.r > 0.4 and color.r > 2 * color.g and color.r > 2 * color.b


func check_view(empty: Vector3) -> void:
	if DisplayServer.get_name() == "headless":
		return
	await RenderingServer.frame_post_draw
	var frame := root.get_texture().get_image()
	check(frame != null and not frame.is_empty() and has_fox(frame, game.fox.position)
		and not has_fox(frame, empty), "Expected visible fox at the new location only")


func retry_on_arrival(_body: Node3D) -> void:
	key(KEY_D, false)
	key(KEY_W, false)
	tap(KEY_R)


func cross_islands() -> void:
	var fox: CharacterBody3D = game.fox
	var start := fox.position
	key(KEY_D, true)
	tap(KEY_SPACE)
	await ticks(15)
	check(fox.position.y > 1 and fox.position.x > start.x + 1, "Jump right")
	tap(KEY_SPACE)
	await ticks(35)
	key(KEY_D, false)
	await ticks(8)
	check(fox.is_on_floor() and fox.position.distance_to(game.MIDDLE) < 0.3,
		"Reject air jump and land on the middle island")
	await check_view(game.START)

	key(KEY_D, true)
	key(KEY_W, true)
	tap(KEY_SPACE)
	await ticks(65)
	key(KEY_D, false)
	key(KEY_W, false)


func run() -> void:
	create_timer(12.0).timeout.connect(_timeout)
	var scene: PackedScene = load(ProjectSettings.get_setting("application/run/main_scene"))
	game = scene.instantiate()
	# Inject retry on the first real contact before the game handles the goal.
	game.get_node("Sun").body_entered.connect(retry_on_arrival, CONNECT_ONE_SHOT)
	root.add_child(game)
	var fox: CharacterBody3D = game.fox
	await ticks(8)
	check(fox.is_on_floor(), "Must start on the island")
	await check_view(game.MIDDLE)

	tap(KEY_P)
	key(KEY_S, true)
	var start := fox.position
	await ticks(10)
	check(game.phase == game.Phase.PAUSE and fox.position == start, "Pause must stop movement")
	tap(KEY_P)
	await ticks(65)
	key(KEY_S, false)
	check(game.phase == game.Phase.SPLASH, "Walking off the island should fail")
	tap(KEY_R)
	await ticks(8)
	check(fox.is_on_floor() and fox.position.distance_to(start) < 0.05, "Retry after splash")

	# The first jump sets up the airborne retry. No tick separates retry and jump.
	for grounded in [true, false]:
		check(fox.is_on_floor() == grounded, "Expected grounded then airborne retry")
		tap(KEY_R)
		tap(KEY_SPACE)
		await physics_frame
		check(fox.is_on_floor() and fox.position.distance_to(start) < 0.05, "Land at spawn before jumping")
		await physics_frame
		check(fox.position.y > start.y and fox.velocity.y > 0, "Jump on the next tick after retry")
	tap(KEY_R)
	await ticks(8)

	await cross_islands()
	check(game.phase == game.Phase.PLAY and fox.position.distance_to(start) < 0.05,
		"Retry on sun contact must start a fresh attempt")
	await cross_islands()
	check(game.phase == game.Phase.WON and fox.position.distance_to(game.FINISH) < 1.5,
		"Diagonal jump must trigger the sun")
	var finish := fox.position
	key(KEY_A, true)
	await ticks(6)
	check(fox.position == finish, "Win must hold until retry")
	key(KEY_A, false)
	tap(KEY_R)
	# Resume before physics has refreshed area overlaps after the teleport.
	tap(KEY_P)
	tap(KEY_P)
	await ticks(8)
	key(KEY_A, true)
	await ticks(6)
	key(KEY_A, false)
	check(game.phase == game.Phase.PLAY and fox.is_on_floor() and fox.position.x < start.x,
		"Replay must accept movement")

	if not failed:
		print("PASS realtime-3d")
	quit(1 if failed else 0)
