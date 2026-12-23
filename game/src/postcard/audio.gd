extends Node
## Ambience, a small tune, tyres on the road and delivery chimes.

const DIR := "res://assets/audio/"

var player: Node
var music_on := true

var _loops := {}
var _voices: Array[AudioStreamPlayer] = []
var _next := 0
var _coast := 0.0


func setup(theme: Dictionary, level_id: String, rider: Node) -> void:
	player = rider
	_loops.ambience = _loop("amb_" + String(theme.ambience), -9.0)
	_loops.tune = _loop("tune_" + level_id, -19.0)
	_loops.tyres = _loop("fx_tyres", -60.0)
	_loops.freewheel = _loop("fx_freewheel", -60.0)
	for i in 5:
		var voice := AudioStreamPlayer.new()
		add_child(voice)
		_voices.append(voice)


func _loop(file: String, volume: float) -> AudioStreamPlayer:
	var stream := (load(DIR + file + ".ogg") as AudioStreamOggVorbis).duplicate() as AudioStreamOggVorbis
	stream.loop = true
	var voice := AudioStreamPlayer.new()
	voice.stream = stream
	voice.volume_db = volume
	add_child(voice)
	voice.play()
	return voice


func play(effect: String, volume := -6.0) -> void:
	if _voices.is_empty():
		return
	var voice := _voices[_next]
	_next = (_next + 1) % _voices.size()
	voice.stream = load(DIR + "fx_" + effect + ".ogg")
	voice.volume_db = volume
	voice.play()


func set_music(on: bool) -> void:
	music_on = on
	if _loops.has("tune"):
		_loops.tune.volume_db = -19.0 if on else -80.0


func _process(delta: float) -> void:
	if player == null:
		return
	var pace: float = clampf(player.get_speed_kph() / 43.0, 0.0, 1.0)
	_loops.tyres.volume_db = linear_to_db(maxf(0.0005, pace * pace * 0.32))
	_loops.tyres.pitch_scale = 0.7 + pace * 0.7
	var coasting: bool = player._adapter.get_throttle() < 0.05 and pace > 0.06
	_coast = move_toward(_coast, 1.0 if coasting else 0.0, delta * 5.0)
	_loops.freewheel.volume_db = linear_to_db(maxf(0.0005, _coast * 0.5))
	_loops.freewheel.pitch_scale = clampf(0.45 + pace * 1.5, 0.3, 2.0)
