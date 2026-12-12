extends CharacterBody3D

## Kinematic traffic agent that follows a closed route.
##
## Cars are placed exactly on a smoothed lane polyline instead of being pushed
## through the physics world. Pushing them with move_and_slide let kerbs,
## bridge parapets, lamp posts and other cars wedge them permanently. The
## collision shape is kept so the rider can still bump into them.

const ACCELERATION_MPS2 := 3.2
const BRAKING_MPS2 := 7.5
const STOP_GAP := 1.6
const CORNER_RADIUS := 7.0
const LANE_HALF_WIDTH := 1.7
const DEADLOCK_SECONDS := 4.0
const GHOST_SECONDS := 2.5

var motion_material: ShaderMaterial
var _wheel_angle := 0.0
var route: Array[Vector3] = []
var cruise_speed := 5.5
var vehicle_length := 3.35
## Distance to the right of the route centreline, in metres. Routes that run
## along road centrelines use this so opposing traffic gets its own lane.
var lane_offset := 0.0

var _path: PackedVector3Array = PackedVector3Array()
var _cumulative: PackedFloat32Array = PackedFloat32Array()
var _path_length := 0.0
var _distance := 0.0
var _speed := 0.0
var _initialized := false
var _start_index := 0
var _blocked_seconds := 0.0
var _ghost_seconds := 0.0
var _player: Node3D
var _terrain: Node
var _blocker: Node3D


func configure(points: Array[Vector3], start_index: int, speed: float, lane := 0.0) -> void:
	route = points
	cruise_speed = speed
	lane_offset = lane
	_start_index = posmod(start_index, maxi(route.size(), 1))
	_build_path()
	_initialized = false


func _ready() -> void:
	add_to_group("traffic")
	add_to_group("obstacle")
	_player = get_tree().get_first_node_in_group("player") as Node3D
	_terrain = get_tree().get_first_node_in_group("terrain_provider")
	_snap_to_terrain()


func get_speed() -> float:
	return _speed


func is_waiting() -> bool:
	return _speed < 0.3


func _physics_process(delta: float) -> void:
	if _path.size() < 2 or _path_length <= 0.01:
		return
	if not _initialized:
		_distance = _project_distance(global_position)
		_initialized = true

	var forward := _tangent_at(_distance)
	var limit := cruise_speed
	limit = minf(limit, _corner_speed_limit())

	var blocking_gap := INF
	_ghost_seconds = maxf(0.0, _ghost_seconds - delta)
	if _ghost_seconds <= 0.0:
		blocking_gap = minf(blocking_gap, _traffic_gap(forward))
	blocking_gap = minf(blocking_gap, _bike_gap(forward))
	if _red_signal_is_ahead(forward):
		limit = 0.0
	if blocking_gap < INF:
		var free_gap := maxf(0.0, blocking_gap - STOP_GAP)
		limit = minf(limit, sqrt(2.0 * BRAKING_MPS2 * 0.6 * free_gap))
		if free_gap < 0.05:
			limit = 0.0

	var braking := limit < _speed or limit < 0.2
	if limit < _speed:
		_speed = move_toward(_speed, limit, BRAKING_MPS2 * delta)
	else:
		_speed = move_toward(_speed, limit, ACCELERATION_MPS2 * delta)

	# Two cars that each see the other in front (typically while crossing a
	# junction from different directions) would otherwise wait forever.
	if _speed < 0.2 and limit < 0.2 and _is_deadlocked(forward):
		_blocked_seconds += delta
	else:
		_blocked_seconds = 0.0
	if _blocked_seconds > DEADLOCK_SECONDS + float(get_instance_id() % 7) * 0.35:
		_blocked_seconds = 0.0
		_ghost_seconds = GHOST_SECONDS

	_distance = fposmod(_distance + _speed * delta, _path_length)
	_place_on_path(delta)
	if motion_material:
		_wheel_angle = fposmod(_wheel_angle + _speed * delta / 0.34, TAU)
		motion_material.set_shader_parameter("phase", _wheel_angle)
		motion_material.set_shader_parameter("braking", 1.0 if braking else 0.0)


func _place_on_path(delta: float) -> void:
	var point := _point_at(_distance)
	var heading := _tangent_at(_distance + 0.6)
	global_position = Vector3(point.x, global_position.y, point.z)
	_snap_to_terrain()
	if heading.length_squared() < 0.001:
		return
	var target_yaw := atan2(-heading.x, -heading.z)
	var blend := 1.0 if delta <= 0.0 else 1.0 - exp(-10.0 * delta)
	rotation.y = lerp_angle(rotation.y, target_yaw, blend)
	rotation.x = lerpf(rotation.x, _surface_pitch(heading), blend)


func _surface_pitch(heading: Vector3) -> float:
	if _terrain == null or not _terrain.has_method("travel_surface_height_at"):
		return 0.0
	var half := maxf(1.0, vehicle_length * 0.45)
	var front := global_position + heading * half
	var back := global_position - heading * half
	var rise := (
		float(_terrain.travel_surface_height_at(front.x, front.z))
		- float(_terrain.travel_surface_height_at(back.x, back.z))
	)
	return clampf(atan2(rise, half * 2.0), -0.35, 0.35)


func _corner_speed_limit() -> float:
	# Slow down ahead of tight corners rather than pivoting through them.
	var here := _tangent_at(_distance)
	var ahead := _tangent_at(_distance + 7.0)
	var turn := clampf(1.0 - here.dot(ahead), 0.0, 2.0)
	return lerpf(cruise_speed, cruise_speed * 0.45, clampf(turn * 2.5, 0.0, 1.0))


func _is_deadlocked(forward: Vector3) -> bool:
	# Queuing behind a car that faces the same way is normal traffic. Only a
	# mutual wait, or one against a car crossing our path, needs breaking.
	if _blocker == null or not is_instance_valid(_blocker):
		return false
	if _blocker.get("_blocker") == self:
		return true
	var blocker_forward := -_blocker.global_transform.basis.z
	var blocker_waiting: bool = _blocker.has_method("is_waiting") and _blocker.is_waiting()
	return blocker_waiting and blocker_forward.dot(forward) < 0.5


func _traffic_gap(forward: Vector3) -> float:
	var best := INF
	_blocker = null
	var right := Vector3(-forward.z, 0.0, forward.x)
	var look := 7.0 + _speed * 1.6
	for other in get_tree().get_nodes_in_group("traffic"):
		if other == self or not other is Node3D:
			continue
		if other.process_mode == Node.PROCESS_MODE_DISABLED:
			continue
		var offset: Vector3 = other.global_position - global_position
		offset.y = 0.0
		var along := offset.dot(forward)
		if along <= 0.0:
			continue
		var other_length: float = other.get("vehicle_length") if other.get("vehicle_length") != null else 3.4
		var gap := along - (vehicle_length + other_length) * 0.5
		if gap > look:
			continue
		if absf(offset.dot(right)) > LANE_HALF_WIDTH + 0.4:
			continue
		# A car coming straight at us is in the opposite lane of a road whose
		# route was drawn without an offset; never stop for oncoming traffic.
		var other_forward := -(other as Node3D).global_transform.basis.z
		if other_forward.dot(forward) < -0.7:
			continue
		if gap < best:
			best = gap
			_blocker = other
	return best


func _bike_gap(forward: Vector3) -> float:
	if _player == null or not is_instance_valid(_player):
		return INF
	var offset := _player.global_position - global_position
	offset.y = 0.0
	var along := offset.dot(forward)
	if along <= 0.0 or along > 9.0:
		return INF
	var right := Vector3(-forward.z, 0.0, forward.x)
	if absf(offset.dot(right)) > LANE_HALF_WIDTH + 0.6:
		return INF
	return along - vehicle_length * 0.5 - 0.5


func _red_signal_is_ahead(direction: Vector3) -> bool:
	for signal_controller in get_tree().get_nodes_in_group("traffic_signal"):
		if signal_controller.has_method("should_stop"):
			if signal_controller.should_stop(global_position, direction):
				return true
	return false


func _snap_to_terrain() -> void:
	if _terrain == null:
		return
	if _terrain.has_method("travel_surface_height_at"):
		global_position.y = (
			_terrain.travel_surface_height_at(global_position.x, global_position.z) + 0.52
		)
	elif _terrain.has_method("ground_height_at"):
		global_position.y = _terrain.ground_height_at(global_position.x, global_position.z) + 0.52


# --- Route geometry -------------------------------------------------------


func _build_path() -> void:
	_path = PackedVector3Array()
	_cumulative = PackedFloat32Array()
	_path_length = 0.0
	if route.size() < 2:
		return
	var points: Array[Vector3] = []
	for point in route:
		var flat := Vector3(point.x, 0.0, point.z)
		if points.is_empty() or points[-1].distance_to(flat) > 0.05:
			points.append(flat)
	if points.size() > 2 and points[0].distance_to(points[-1]) < 0.05:
		points.pop_back()
	if points.size() < 2:
		return
	if not is_zero_approx(lane_offset):
		points = _offset_loop(points, lane_offset)
	var smoothed := _fillet_loop(points) if points.size() > 2 else points
	for point in smoothed:
		_path.append(point)
	_cumulative.append(0.0)
	for index in range(1, _path.size() + 1):
		var from := _path[index - 1]
		var to := _path[index % _path.size()]
		_path_length += from.distance_to(to)
		_cumulative.append(_path_length)


func _offset_loop(points: Array[Vector3], offset: float) -> Array[Vector3]:
	var result: Array[Vector3] = []
	var count := points.size()
	for index in count:
		var previous := points[(index - 1 + count) % count]
		var current := points[index]
		var following := points[(index + 1) % count]
		var incoming := (current - previous).normalized()
		var outgoing := (following - current).normalized()
		var right_in := Vector3(-incoming.z, 0.0, incoming.x)
		var right_out := Vector3(-outgoing.z, 0.0, outgoing.x)
		var miter := (right_in + right_out)
		if miter.length_squared() < 0.0001:
			miter = right_out
		miter = miter.normalized()
		var scale := 1.0 / maxf(0.35, miter.dot(right_out))
		result.append(current + miter * offset * scale)
	return result


func _fillet_loop(points: Array[Vector3]) -> Array[Vector3]:
	var result: Array[Vector3] = []
	var count := points.size()
	for index in count:
		var previous := points[(index - 1 + count) % count]
		var current := points[index]
		var following := points[(index + 1) % count]
		var to_previous := previous - current
		var to_following := following - current
		var length_in := to_previous.length()
		var length_out := to_following.length()
		if length_in < 0.01 or length_out < 0.01:
			result.append(current)
			continue
		var dir_in := to_previous / length_in
		var dir_out := to_following / length_out
		var angle := dir_in.angle_to(dir_out)
		if angle > PI - 0.08:
			result.append(current)
			continue
		var trim := minf(
			CORNER_RADIUS / tan(angle * 0.5),
			minf(length_in, length_out) * 0.45
		)
		var start := current + dir_in * trim
		var finish := current + dir_out * trim
		var steps := 6
		for step in steps + 1:
			var t := float(step) / float(steps)
			# Quadratic Bezier through the corner keeps tangents continuous.
			var a := start.lerp(current, t)
			var b := current.lerp(finish, t)
			result.append(a.lerp(b, t))
	return result


func _segment_index_at(distance: float) -> int:
	var d := fposmod(distance, _path_length)
	var low := 0
	var high := _path.size() - 1
	while low < high:
		var middle := (low + high + 1) >> 1
		if _cumulative[middle] <= d:
			low = middle
		else:
			high = middle - 1
	return low


func _point_at(distance: float) -> Vector3:
	var d := fposmod(distance, _path_length)
	var index := _segment_index_at(d)
	var from := _path[index]
	var to := _path[(index + 1) % _path.size()]
	var length := _cumulative[index + 1] - _cumulative[index]
	if length <= 0.0001:
		return from
	return from.lerp(to, (d - _cumulative[index]) / length)


func _tangent_at(distance: float) -> Vector3:
	var index := _segment_index_at(distance)
	var from := _path[index]
	var to := _path[(index + 1) % _path.size()]
	var tangent := to - from
	tangent.y = 0.0
	if tangent.length_squared() < 0.000001:
		return -global_transform.basis.z
	return tangent.normalized()


func _project_distance(at: Vector3) -> float:
	var flat := Vector2(at.x, at.z)
	var best_distance := INF
	var best_along := 0.0
	# Prefer the segment that leads to the configured start waypoint so
	# overlapping loops still start on the intended stretch.
	for index in _path.size():
		var from := Vector2(_path[index].x, _path[index].z)
		var next := _path[(index + 1) % _path.size()]
		var to := Vector2(next.x, next.z)
		var segment := to - from
		var weight := 0.0
		if segment.length_squared() > 0.0001:
			weight = clampf((flat - from).dot(segment) / segment.length_squared(), 0.0, 1.0)
		var distance := flat.distance_to(from.lerp(to, weight))
		if not route.is_empty() and segment.length_squared() > 0.0001:
			var goal := route[_start_index]
			if segment.dot(Vector2(goal.x, goal.z) - flat) < 0.0:
				distance += 0.75
		if distance < best_distance - 0.01:
			best_distance = distance
			best_along = _cumulative[index] + segment.length() * weight
	return best_along


## Places the car a fraction of the way around its loop. Used when spawning so
## cars on the same loop start evenly spaced instead of stacked together.
func place_at_fraction(fraction: float) -> void:
	if _path_length <= 0.0:
		return
	_distance = fposmod(fraction, 1.0) * _path_length
	_initialized = true
	_speed = cruise_speed * 0.6
	_place_on_path(0.0)
