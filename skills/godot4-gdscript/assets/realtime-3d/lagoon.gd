extends Node3D

# All measurements are in metres. Each island's grass surface is at y = 0.
func piece(parent: Node3D, mesh: PrimitiveMesh, at: Vector3, tint: Color) -> MeshInstance3D:
	var part := MeshInstance3D.new()
	var paint := StandardMaterial3D.new()
	paint.albedo_color = tint
	paint.roughness = 1.0
	part.mesh = mesh
	part.material_override = paint
	part.position = at
	parent.add_child(part)
	return part


func cone(parent: Node3D, at: Vector3, top: float, bottom: float, height: float,
		tint: Color) -> MeshInstance3D:
	var mesh := CylinderMesh.new()
	mesh.radial_segments = 16
	mesh.top_radius = top
	mesh.bottom_radius = bottom
	mesh.height = height
	return piece(parent, mesh, at, tint)


func island(center: Vector3, radius: float) -> void:
	var body := StaticBody3D.new()
	body.position = center
	add_child(body)
	var shape := CylinderShape3D.new()
	shape.radius = radius
	shape.height = 1.6
	var floor_shape := CollisionShape3D.new()
	floor_shape.shape = shape
	floor_shape.position.y = -0.8
	body.add_child(floor_shape)
	if DisplayServer.get_name() == "headless":
		return
	cone(body, Vector3.DOWN * 0.1, radius, radius, 0.2, "81ca48")
	cone(body, Vector3.DOWN * 0.45, radius, radius + 0.1, 0.5, "e99b52")
	cone(body, Vector3.DOWN * 1.15, radius + 0.1, radius + 0.35, 0.9, "ffda8f")
	cone(body, Vector3.DOWN * 1.59, radius + 0.55, radius + 0.55, 0.02, "b9fff3")


func palm(at: Vector3) -> void:
	cone(self, at + Vector3.UP * 1.5, 0.09, 0.19, 3.0, "ad5c33")
	for i in 7:
		var angle := i * TAU / 7
		var axis := Vector3(sin(angle), 0, cos(angle))
		var leaf := cone(self, at + axis * 0.6 + Vector3.UP * 3, 0.0, 0.35, 1.25,
			"14a164" if i % 2 else "60c03a")
		leaf.rotation = Vector3(1.7, angle, 0)
		leaf.scale.z = 0.36


func decorate(fox: Node3D, sun: Node3D) -> void:
	var sea := PlaneMesh.new()
	sea.size = Vector2(32, 32)
	piece(self, sea, Vector3.DOWN * 1.6, "189cba")
	var rng := RandomNumberGenerator.new()
	rng.seed = 104
	for i in 90:
		var pos := Vector3(rng.randf_range(-9, 9), -1.56, rng.randf_range(-10, 6))
		var ripple := cone(self, pos, 0.35, 0.35, 0.01, "65e1e4")
		ripple.scale.z = 0.16
		ripple.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	palm(Vector3(-6.3, 0, 1.2))
	palm(Vector3(5.85, 0, -1.5))

	var ring := TorusMesh.new()
	ring.inner_radius = 0.76
	ring.outer_radius = 0.94
	piece(sun, ring, Vector3.ZERO, "ee8103").rotation.x = 1.1
	cone(sun, Vector3.UP * 0.2, 0, 0.44, 0.4, "ffef4c")
	cone(sun, Vector3.DOWN * 0.2, 0.44, 0, 0.4, "ffbb00")

	var red := Color("f93918")
	cone(fox, Vector3(0, 0.37, 0), 0.29, 0.32, 0.68, red)
	cone(fox, Vector3(0, 0.8, 0.08), 0.42, 0.35, 0.48, red)
	cone(fox, Vector3(0, 0.73, 0.42), 0.14, 0.1, 0.14, Color.WHITE)
	for side in [-1, 1]:
		cone(fox, Vector3(side * 0.19, 0.08, 0.2), 0.15, 0.15, 0.16, "572339")
		cone(fox, Vector3(side * 0.23, 1.17, 0.08), 0.0, 0.18, 0.4, red)
		cone(fox, Vector3(side * 0.17, 0.87, 0.42), 0.05, 0.05, 0.12, "211435")
	cone(fox, Vector3(0, 0.48, -0.46), 0.22, 0.08, 0.62, red).rotation.x = -1
	cone(fox, Vector3(0, 0.73, -0.85), 0.0, 0.22, 0.34, Color.WHITE).rotation.x = -1
