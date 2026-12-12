extends CharacterBody3D

# Shoulder height, half leg spacing and tail pivot in the original mesh.
const ANATOMY := {
	"horse": Vector4(1.0, 0.624, 1.32, 0.94),
	"cow": Vector4(1.0, 0.624, 1.24, 0.96),
	"pig": Vector4(0.4, 0.358, 0.57, 0.54),
	"dog": Vector4(0.4, 0.294, 0.63, 0.36),
	"fox": Vector4(0.4, 0.294, 0.63, 0.36),
	"goose": Vector4(0.36, 0.04, 0.52, 0.35),
}

var motion_material: ShaderMaterial
var _cycle_length := 1.0
var _phase := 0.0
var _stride := 0.0
var _clock := 0.0


func setup_motion(species: String, model_scale: float) -> void:
	var anatomy: Vector4 = ANATOMY[species]
	_cycle_length = anatomy.x * model_scale * 2.35
	_clock = float(hash(name) % 500) * 0.1
	motion_material = ShaderMaterial.new()
	motion_material.shader = preload("res://assets/shaders/animal_motion.gdshader")
	motion_material.set_shader_parameter("anatomy", anatomy)
	motion_material.set_shader_parameter("goose", species == "goose")
	motion_material.set_shader_parameter("long_tail", species in ["horse", "cow"])


func move_animal(delta: float) -> void:
	if velocity.length_squared() > 0.01:
		var heading := atan2(-velocity.x, -velocity.z)
		rotation.y = rotate_toward(rotation.y, heading, delta * 6.0)
	move_and_slide()
	if motion_material == null:
		return
	var distance := get_position_delta().length()
	_clock += delta
	_phase = fmod(_phase + TAU * minf(distance / _cycle_length, delta * 3.8), TAU)
	_stride = move_toward(_stride, clampf(distance / (delta * 0.4), 0.0, 1.0), delta * 7.0)
	motion_material.set_shader_parameter("phase", _phase)
	motion_material.set_shader_parameter("stride", _stride)
	motion_material.set_shader_parameter("clock", _clock)
