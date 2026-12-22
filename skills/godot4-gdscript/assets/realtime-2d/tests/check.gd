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
	event.pressed = down
	event.keycode = code
	# Older headless drivers can swallow discrete events before _unhandled_input.
	if DisplayServer.get_name() == "headless" and Engine.get_version_info().minor < 5 \
			and code in [KEY_SPACE, KEY_P, KEY_R]:
		root.push_unhandled_input(event)
	else:
		Input.parse_input_event(event)
		Input.flush_buffered_events()


func tap(code: Key) -> void:
	key(code, true)
	key(code, false)


func ticks(count: int) -> void:
	for i in range(count):
		await physics_frame


func shows_runner(frame: Image, center: Vector2) -> bool:
	if frame == null or frame.is_empty():
		return false
	var scale := Vector2(frame.get_size()) / root.get_visible_rect().size
	var head := frame.get_pixelv(Vector2i((center + Vector2(-6, -6)) * scale))
	var scarf := frame.get_pixelv(Vector2i((center + Vector2(0, 4)) * scale))
	return head.r > 0.9 and head.g > 0.9 and head.b > 0.9 \
		and scarf.r > 0.8 and scarf.g < 0.4 and scarf.b < 0.4


func retry_on_arrival(body: Node2D) -> void:
	if body != game.runner:
		return
	game.get_node("Flag").body_entered.disconnect(retry_on_arrival)
	key(KEY_RIGHT, false)
	tap(KEY_R)


func cross_valley(initial: Image) -> void:
	var runner: CharacterBody2D = game.runner
	var start := runner.position
	var rendered := DisplayServer.get_name() != "headless"
	key(KEY_RIGHT, true)
	await ticks(22)
	tap(KEY_SPACE)
	await ticks(17)
	check(runner.position.y < start.y - 80 and runner.velocity.y < 0, "Jump must rise")
	tap(KEY_SPACE)
	await ticks(10)
	check(runner.velocity.y > 0, "No double jump in flight")
	if rendered:
		await RenderingServer.frame_post_draw
		var frame := root.get_texture().get_image()
		check(shows_runner(frame, runner.position) and not shows_runner(frame, start)
			and not shows_runner(initial, runner.position), "Expected visible movement")

	# Approach each takeoff point, allowing for extra ticks during screen readback.
	for edge in [410, 662]:
		for i in range(65):
			if runner.position.x >= edge:
				break
			await physics_frame
		check(runner.is_on_floor(), "Land before next jump")
		tap(KEY_SPACE)
	await ticks(55)
	key(KEY_RIGHT, false)


func run() -> void:
	create_timer(12.0).timeout.connect(_timeout)
	var scene: PackedScene = load(ProjectSettings.get_setting("application/run/main_scene"))
	game = scene.instantiate()
	# Inject retry on the first real contact before the game handles the goal.
	game.get_node("Flag").body_entered.connect(retry_on_arrival)
	root.add_child(game)
	await ticks(4)
	var runner: CharacterBody2D = game.runner
	var start := runner.position
	var rendered := DisplayServer.get_name() != "headless"
	var initial: Image
	check(runner.is_on_floor(), "Expected initial contact")
	if rendered:
		await RenderingServer.frame_post_draw
		initial = root.get_texture().get_image()
		check(shows_runner(initial, start), "Expected visible rabbit at launch")

	key(KEY_D, true)
	await ticks(18)
	tap(KEY_P)
	var stopped := runner.position
	tap(KEY_SPACE)
	await ticks(6)
	check(stopped.x > start.x + 50 and runner.position == stopped
		and game.state == game.State.PAUSED, "Pause must freeze held movement")
	tap(KEY_P)
	await ticks(4)
	check(runner.position.x > stopped.x and runner.is_on_floor(), "Resume without a queued jump")
	await ticks(52)
	key(KEY_D, false)
	check(game.state == game.State.FELL, "Running off the first edge should lose")
	tap(KEY_R)
	await ticks(4)
	check(runner.position.is_equal_approx(start) and runner.is_on_floor(), "Retry after fall")

	# The first jump sets up the airborne retry. No tick separates retry and jump.
	for grounded in [true, false]:
		check(runner.is_on_floor() == grounded, "Expected grounded then airborne retry")
		tap(KEY_R)
		tap(KEY_SPACE)
		await physics_frame
		check(runner.is_on_floor() and runner.position.is_equal_approx(start), "Land at spawn before jumping")
		await physics_frame
		check(runner.position.y < start.y and runner.velocity.y < 0, "Jump on the next tick after retry")
	tap(KEY_R)
	await ticks(4)

	await cross_valley(initial)
	check(game.state == game.State.RUNNING and runner.position.is_equal_approx(start),
		"Retry on flag contact must start a fresh attempt")
	await cross_valley(initial)
	check(game.state == game.State.WON, "Touch the flag")
	var finish := runner.position
	key(KEY_LEFT, true)
	await ticks(5)
	check(runner.position == finish, "Win must hold")
	tap(KEY_R)
	await ticks(6)
	key(KEY_LEFT, false)
	check(game.state == game.State.RUNNING and runner.position.x < start.x, "Replay must accept input")
	if not failed:
		print("PASS realtime-2d")
	quit(1 if failed else 0)
