extends SceneTree

# Run against the configured main scene. Never call the movement code directly.
var game
var failed := false


func _initialize() -> void:
	run.call_deferred()


func check(ok: bool, detail: String) -> void:
	if not ok:
		push_error(detail)
		failed = true


func press(code: Key) -> void:
	for down in [true, false]:
		var event := InputEventKey.new()
		event.keycode = code
		event.pressed = down
		# Older headless displays can consume keys before the unhandled stage.
		if DisplayServer.get_name() == "headless":
			root.push_unhandled_input(event)
		else:
			Input.parse_input_event(event)
		await process_frame


func shows_ferry(frame: Image, cell: Vector2i) -> bool:
	# Sample inside the sail and hull, away from antialiased edges and the wake.
	var center: Vector2 = game.ORIGIN + Vector2(cell) * game.STEP
	# The viewport texture includes stretching but excludes the window's black bars.
	var pixel_scale := Vector2(frame.get_size()) / root.get_visible_rect().size
	var transform: Transform2D = game.get_global_transform_with_canvas().scaled(pixel_scale)
	var sail := frame.get_pixelv(Vector2i(transform * (center + Vector2(-7, -2))))
	var hull := frame.get_pixelv(Vector2i(transform * (center + Vector2(0, 10))))
	return sail.r > 0.8 and sail.g > 0.8 and sail.b > 0.8 \
		and hull.r > 0.8 and hull.g < 0.7 and hull.b < 0.6


func save_capture(frame: Image, path: String) -> int:
	# Concurrent runs may both have passed the startup check. Only the process
	# that creates this directory can check and write the destination.
	var lock := path + ".lock"
	if DirAccess.make_dir_absolute(lock) != OK:
		push_error("Cannot reserve capture path. Use a fresh output directory: " + path)
		return 2

	var status := 0
	if FileAccess.file_exists(path):
		push_error("Capture already exists: " + path)
		status = 2
	elif frame == null or frame.is_empty() or frame.save_png(path) != OK:
		push_error("Could not save active play: " + path)
		status = 1
	if DirAccess.remove_absolute(lock) != OK:
		push_warning("Could not remove capture lock: " + lock)
	return status


func capture_fork(path: String) -> int:
	await RenderingServer.frame_post_draw
	var frame := root.get_texture().get_image()
	check(frame != null and not frame.is_empty() and shows_ferry(frame, Vector2i(2, 2)),
		"Expected ferry at first lantern")
	return save_capture(frame, path)


func run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 3:
		push_error("Expected movement, optional fork and optional blocked captures")
		quit(2)
		return
	for path in args:
		if (args.count(path) > 1 or DisplayServer.get_name() == "headless" or not path.is_absolute_path()
				or not path.ends_with(".png") or FileAccess.file_exists(path)):
			push_error("Capture needs a rendered display and a new absolute .png path")
			quit(2)
			return

	var scene: PackedScene = load(ProjectSettings.get_setting("application/run/main_scene"))
	game = scene.instantiate()
	root.add_child(game)
	await process_frame
	var start := Vector2i(0, 2)
	var destination := Vector2i(2, 1)
	if args.size() >= 1:
		await RenderingServer.frame_post_draw
		var initial := root.get_texture().get_image()
		check(initial != null and not initial.is_empty() and shows_ferry(initial, start)
			and not shows_ferry(initial, destination), "Expected ferry at launch")
	await press(KEY_LEFT)
	check(game.voyage.wake.is_empty() and game.blocked, "Edge must block input")
	await press(KEY_RIGHT)
	await press(KEY_UP)
	check(game.voyage.boat == Vector2i(1, 2) and game.blocked, "Reef must block input")
	await press(KEY_RIGHT)
	check(game.voyage.boat == Vector2i(2, 2) and game.voyage.collected == 1
		and not game.blocked, "First lantern must clear the reef rejection")
	if args.size() >= 2:
		var saved := await capture_fork(args[1])
		if saved != 0:
			quit(saved)
			return
	var wake: Array = game.voyage.wake.duplicate()
	await press(KEY_LEFT)
	check(game.voyage.boat == Vector2i(2, 2) and game.voyage.collected == 1
		and game.voyage.wake == wake and wake.size() == 2 and game.blocked,
		"Collect once and reject a return through the wake")
	if args.size() == 3:
		var saved := await capture_fork(args[2])
		if saved != 0:
			quit(saved)
			return
	await press(KEY_UP)
	check(game.voyage.boat == destination and game.voyage.collected == 1
		and not game.blocked, "Next legal move must clear the wake rejection")
	if args.size() >= 1:
		await RenderingServer.frame_post_draw
		var frame := root.get_texture().get_image()
		check(frame != null and not frame.is_empty() and shows_ferry(frame, destination)
			and not shows_ferry(frame, start), "Expected ferry to move on screen")
		var status := save_capture(frame, args[0])
		if status != 0:
			quit(status)
			return

	# Reach the flag early along the top edge, then box the boat into a dead end.
	await press(KEY_R)
	for key in [KEY_UP, KEY_UP, KEY_RIGHT, KEY_RIGHT, KEY_RIGHT, KEY_RIGHT, KEY_RIGHT,
			KEY_RIGHT, KEY_DOWN, KEY_DOWN]:
		await press(key)
	check(game.voyage.boat == Vector2i(6, 1) and game.blocked, "Port must stay locked")
	check(game.voyage.stranded(), "Dead end must be recognized")
	await press(KEY_R)
	check(game.voyage.boat == Vector2i(0, 2) and game.voyage.collected == 0
		and game.voyage.wake.is_empty() and not game.blocked, "Restart must clear the voyage")

	# Both choices at the first lantern must still lead to the harbor.
	for first in [KEY_UP, KEY_DOWN]:
		var other := KEY_DOWN if first == KEY_UP else KEY_UP
		var route := "north" if first == KEY_UP else "south"
		for key in [KEY_RIGHT, KEY_RIGHT, first, first, KEY_RIGHT, KEY_RIGHT,
				other, other, other, other, KEY_RIGHT, KEY_RIGHT, first, first]:
			await press(key)
		check(game.voyage.collected == 3 and game.voyage.boat == Vector2i(6, 2),
			"All lanterns must unlock the port via " + route)
		print(route, " lanterns=", game.voyage.collected, " boat=", game.voyage.boat)
		await press(KEY_LEFT)
		check(game.voyage.boat == Vector2i(6, 2), "Finished voyage must stay complete")
		await press(KEY_R)
	await press(KEY_RIGHT)
	check(game.voyage.boat == Vector2i(1, 2) and game.voyage.collected == 0,
		"Replay must accept input")
	if not failed:
		print("PASS Night Ferry: blocked moves, collection, stranded, restart, port, replay")
	quit(1 if failed else 0)
