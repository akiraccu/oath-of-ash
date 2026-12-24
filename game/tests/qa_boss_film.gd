extends "res://tests/boss_film.gd"
## The same film, but phase 2 starts like in the game: the fight is on, so his name and his health are on the screen.   --part=1|2
func stage(ph: int, gap: float) -> void:
	if ph == 2: b.start_fight()
	await super(ph, gap)
