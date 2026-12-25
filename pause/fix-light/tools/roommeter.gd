extends Node
## stands in for the new lines of daylight.gd: the own meter works in rooms, too
var d: Daylight
var on := false
var opened := 1.0
var goal := 0.0
var middle := 114.0
var share := 0.85
var meter: SubViewport

func _init() -> void:
	process_priority = 1000

func _ready() -> void:
	meter = load("res://scripts/meter.gd").new()
	add_child(meter)

func _process(delta: float) -> void:
	if not on:
		opened = 1.0
		goal = 0.0
		return
	meter.ask()
	if meter.fresh:
		meter.fresh = false
		var wrong := log(middle / meter.middle) if meter.middle > 0.0 else 0.0
		goal = clampf((log(opened) + wrong) * share, -log(3.5), log(1.3)) if absf(wrong) > 0.04 else log(opened)
	opened = exp(move_toward(log(opened), goal, 0.2 if d._settling > 0 else delta * 0.8))
	d.eye.auto_exposure_scale *= lerpf(1.0, opened, d._inside)
