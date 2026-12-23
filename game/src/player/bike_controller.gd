extends CharacterBody3D
class_name BikeController

signal obstacle_hit(total_collisions: int)

@export var input_adapter_path: NodePath
@export var maximum_speed_mps := 12.0
@export var acceleration_mps2 := 4.5
@export var coast_deceleration_mps2 := 1.8
@export var braking_mps2 := 9.0
@export var maximum_turn_rate := 1.55
@export var steering_response := 5.0
@export_range(0.0, 0.14, 0.005) var camera_lean_amount := 0.075
@export_range(0.001, 0.01, 0.001) var mouse_look_sensitivity := 0.003
## Largest visual handlebar rotation, reached at walking pace. At speed riders
## steer mostly by leaning, so the bars turn less.
@export_range(0.0, 0.8, 0.01) var handlebar_max_angle := 0.42

@onready var _camera: Camera3D = $Camera3D
@onready var _headlight: SpotLight3D = $Camera3D/BikeHeadlight
@onready var _adapter: BikeInputAdapter = get_node(input_adapter_path) as BikeInputAdapter

var _grade_assist := 0.0
var _speed_mps := 0.0
var _turn_rate := 0.0
var _collision_count := 0
var _collision_cooldown := 0.0
var _start_transform: Transform3D
var _gravity := 9.8
var _camera_base_position := Vector3.ZERO
var _ride_phase := 0.0
var _mouse_looking := false
var _previous_mouse_mode := Input.MOUSE_MODE_VISIBLE
var _look_offset := Vector2.ZERO
var _steering_pivot: Node3D
var _steering_pivot_basis := Basis.IDENTITY
var _handlebar_angle := 0.0


func _ready() -> void:
	add_to_group("player")
	_start_transform = global_transform
	_camera_base_position = _camera.position
	_gravity = float(ProjectSettings.get_setting("physics/3d/default_gravity", 9.8))
	_headlight.add_to_group("bike_headlight")
	_steering_pivot = _camera.get_node_or_null("BikeCockpit/SteeringPivot") as Node3D
	if _steering_pivot != null:
		_steering_pivot_basis = _steering_pivot.transform.basis


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_RIGHT:
		if event.pressed:
			_previous_mouse_mode = Input.mouse_mode
			_mouse_looking = true
			Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
		else:
			_stop_mouse_look()
		get_viewport().set_input_as_handled()
	elif event is InputEventMouseMotion and _mouse_looking:
		_look_offset.x = clampf(
			_look_offset.x - event.screen_relative.x * mouse_look_sensitivity, -PI, PI
		)
		_look_offset.y = clampf(
			_look_offset.y - event.screen_relative.y * mouse_look_sensitivity,
			deg_to_rad(-75.0), deg_to_rad(75.0)
		)
		_camera.rotation.x = _look_offset.y
		_camera.rotation.y = _look_offset.x
		get_viewport().set_input_as_handled()


func _notification(what: int) -> void:
	if what in [NOTIFICATION_PAUSED, NOTIFICATION_APPLICATION_FOCUS_OUT, NOTIFICATION_EXIT_TREE]:
		_stop_mouse_look()


func _stop_mouse_look() -> void:
	if _mouse_looking:
		Input.mouse_mode = _previous_mouse_mode
	_mouse_looking = false
	_look_offset = Vector2.ZERO
	if is_instance_valid(_camera):
		_camera.rotation.x = 0.0
		_camera.rotation.y = 0.0


func _physics_process(delta: float) -> void:
	if _adapter.is_reset_just_pressed() or global_position.y < -5.0:
		_reset_to_start()
		return

	var throttle := _adapter.get_throttle()
	var brake := _adapter.get_brake()
	# The horizontal component of the floor normal points downhill. Filter
	# short seams and cap the effect so a steep street stays climbable.
	var slope := get_floor_normal().dot(-global_basis.z) if is_on_floor() else 0.0
	_grade_assist = lerpf(_grade_assist, clampf(slope, -0.26, 0.26), 1.0 - exp(-6.0 * delta))
	var gravity_pull := _gravity * _grade_assist
	var speed_limit := maximum_speed_mps + gravity_pull * 1.4
	var target_speed := throttle * speed_limit
	if brake > 0.0:
		target_speed = 0.0
	var accelerating := target_speed > _speed_mps
	var change := acceleration_mps2 if accelerating else coast_deceleration_mps2
	if accelerating:
		change += gravity_pull
	else:
		change = maxf(0.35, change - gravity_pull)
	_speed_mps = move_toward(_speed_mps, target_speed, change * delta)
	_speed_mps = move_toward(_speed_mps, 0.0, braking_mps2 * brake * delta)

	var steer := _adapter.get_steer()
	var speed_ratio := clampf(_speed_mps / maximum_speed_mps, 0.0, 1.0)
	# Tight hairpins at low speed, gentler corrections at cruising speed.
	var authority := lerpf(0.42, 1.0, smoothstep(0.0, 0.55, speed_ratio))
	var desired_turn_rate := steer * maximum_turn_rate * authority
	var releasing := absf(desired_turn_rate) < absf(_turn_rate) or desired_turn_rate * _turn_rate < 0.0
	var response := steering_response * (2.1 if releasing else 1.25)
	var steering_blend := 1.0 - exp(-response * delta)
	_turn_rate = lerpf(_turn_rate, desired_turn_rate, steering_blend)
	rotate_y(-_turn_rate * delta)

	if not is_on_floor():
		velocity.y -= _gravity * delta
	else:
		velocity.y = 0.0
	var forward := -global_transform.basis.z.normalized()
	velocity.x = forward.x * _speed_mps
	velocity.z = forward.z * _speed_mps
	move_and_slide()

	_camera.rotation.z = lerpf(_camera.rotation.z, -_turn_rate / maximum_turn_rate * camera_lean_amount * speed_ratio, steering_blend)
	_update_handlebar(steer, speed_ratio, delta)
	_ride_phase += delta * (2.0 + _speed_mps * 0.75)
	var ride_bob := sin(_ride_phase) * 0.012 * speed_ratio
	_camera.position.y = _camera_base_position.y + ride_bob
	_camera.fov = lerpf(_camera.fov, lerpf(75.0, 82.0, speed_ratio), steering_blend)
	_detect_obstacle_hit(delta)


func _update_handlebar(steer: float, speed_ratio: float, delta: float) -> void:
	if _steering_pivot == null:
		return
	var reach := lerpf(1.0, 0.45, speed_ratio)
	var target := -steer * handlebar_max_angle * reach
	_handlebar_angle = lerpf(_handlebar_angle, target, 1.0 - exp(-12.0 * delta))
	_steering_pivot.transform.basis = _steering_pivot_basis * Basis(Vector3.UP, _handlebar_angle)


func get_handlebar_angle() -> float:
	return _handlebar_angle


func get_speed_kph() -> float:
	return _speed_mps * 3.6


func get_turn_rate() -> float:
	return _turn_rate


func get_collision_count() -> int:
	return _collision_count


func apply_bike_style(style: String) -> void:
	var cockpit := _camera.get_node_or_null("BikeCockpit")
	if cockpit == null:
		return
	var frame_color := Color("a83f38")
	match style:
		"ocean_blue":
			frame_color = Color("3d77a8")
		"sunset_gold":
			frame_color = Color("e0a63b")
	for node in cockpit.find_children("*", "MeshInstance3D", true, false):
		var surface := node as MeshInstance3D
		if not surface.is_in_group("bike_style_surface") or surface.material_override == null:
			continue
		var material := surface.material_override.duplicate() as StandardMaterial3D
		material.albedo_color = frame_color
		surface.material_override = material


func set_reset_transform_to_current() -> void:
	_start_transform = global_transform


## Lets a level put the rider back on the nearest road instead of at the start.
func set_reset_transform(value: Transform3D) -> void:
	_start_transform = value


func reset_ride() -> void:
	_reset_to_start()


func _detect_obstacle_hit(delta: float) -> void:
	_collision_cooldown = maxf(0.0, _collision_cooldown - delta)
	if _collision_cooldown > 0.0:
		return
	for index in get_slide_collision_count():
		var collision := get_slide_collision(index)
		var collider := collision.get_collider()
		if collider is Node and collider.is_in_group("obstacle"):
			_collision_count += 1
			_collision_cooldown = 0.6
			_speed_mps *= 0.65
			obstacle_hit.emit(_collision_count)
			return


func _reset_to_start() -> void:
	_stop_mouse_look()
	global_transform = _start_transform
	velocity = Vector3.ZERO
	_grade_assist = 0.0
	_speed_mps = 0.0
	_turn_rate = 0.0
	_handlebar_angle = 0.0
	if _steering_pivot != null:
		_steering_pivot.transform.basis = _steering_pivot_basis
